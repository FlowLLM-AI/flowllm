import pytest

from flowllm import Application, AppSpec, BaseTask, FlowError
from flowllm.builtin.config import DEFAULT, MANAGED, OPERATIONS
from flowllm.components.machine.gpu import apple
from flowllm.config import ApplicationConfig, ServiceConfig, loader, merge, resource
from flowllm.core import Caller, Paths
from flowllm.core.scope import current_caller
from flowllm.daemon.storage import Store
from flowllm.schema import ManageJobsRequest, MCPConfig
from flowllm.services import Access


def test_task_catalog_uses_the_frozen_application_registry():
    class Example(Application):
        spec = AppSpec("example", "1", register=lambda reg: reg.register("task", "sample", BaseTask))

    app = Example()
    assert app.registry.frozen
    assert "tasks" not in vars(app)
    catalog = app.tasks
    assert catalog.get("sample") is BaseTask
    assert app.tasks is catalog


def test_runtime_preset_only_overrides_builtin_jobs():
    defaults = resource(DEFAULT)
    assert set(defaults) == {"jobs"}
    for job in defaults["jobs"].values():
        assert set(job) == {"description", "steps", "enable_serve"}
    assert Application().config.model_dump(exclude={"jobs"}) == ApplicationConfig().model_dump(
        exclude={"jobs"}
    )


def test_framework_presets_can_be_enabled_and_overridden(monkeypatch):
    defaults = resource(DEFAULT)
    defaults["presets"] = ["operations"]
    monkeypatch.setattr(loader, "resource", lambda ref: defaults if ref == DEFAULT else resource(ref))
    assert "machine_status" in Application().config.jobs
    assert "machine_status" not in Application(presets=[]).config.jobs


def test_client_url_for_local_and_wildcard_listeners():
    assert ServiceConfig().client_url == "http://127.0.0.1:8080"
    assert ServiceConfig(host="0.0.0.0", port=9090).client_url == "http://127.0.0.1:9090"
    for host in ("::", "::1", "[::1]"):
        assert ServiceConfig(host=host).client_url == "http://[::1]:8080"


@pytest.mark.parametrize(
    ("operations", "managed", "expected"),
    [(False, False, 4), (True, False, 8), (False, True, 6), (True, True, 10)],
)
def test_builtin_configs(operations, managed, expected):
    registry, cfg, _ = Application.plan({"presets": ["operations"] if operations else []}, managed)
    assert len(cfg.jobs) == expected
    assert ("manage_task" in cfg.jobs) == managed
    assert ("manage_service" in cfg.jobs) == managed
    assert {j for j, c in cfg.jobs.items() if c.enable_serve} == {"help", "version", "health_check"}
    for job, spec in cfg.jobs.items():
        assert registry.get("step", spec.steps[0]["backend"])
        assert spec.steps[0]["backend"] == job + "_step"
    expected_config = resource(DEFAULT)
    if operations:
        expected_config = merge(expected_config, resource(OPERATIONS))
        expected_config["presets"] = ["operations"]
    if managed:
        expected_config = merge(expected_config, resource(MANAGED))
    assert type(cfg).model_validate(expected_config) == cfg


def test_mcp_names_are_literal_and_scoped_to_the_transport():
    assert Application().config.service.mcp.tool_name("version") == "version"
    mcp = MCPConfig(prefix="demo.v1-")
    assert mcp.tool_name("demo") == "demo.v1-demo"
    assert MCPConfig(prefix="flowdemo_").tool_name("greet") == "flowdemo_greet"
    assert len(mcp.tool_name("a" * 120)) == 128
    with pytest.raises(ValueError, match="128 characters"):
        mcp.tool_name("a" * 121)
    with pytest.raises(ValueError, match="prefix"):
        MCPConfig(prefix="bad prefix/")


async def test_embedded_scope_can_only_narrow():
    outer = Caller("user", {"machine_status": {"sections": ["memory", "cpu"]}, "version": {}})
    inner = Caller("host", {"machine_status": {"sections": ["memory", "disk"]}})
    token = current_caller.set(outer)
    try:
        async with Application(presets=["operations"], scope=inner) as app:
            assert not (await app.call("version")).success
            assert (await app.call("machine_status", sections=["disk"])).metadata["error"][
                "code"
            ] == "forbidden"
            assert set((await app.call("machine_status")).answer["sections"]) == {"memory"}
    finally:
        current_caller.reset(token)


def test_public_routes_and_local_only(monkeypatch):
    monkeypatch.delenv("FLOWLLM_TOKEN", raising=False)
    app = Application(
        presets=["operations"],
        jobs={"manage_jobs": {"enable_serve": True}, "version": {"requires_auth": True}},
    )
    public = Access(app).authenticate({}, "http")
    assert set(app.job_manager.public(public)) == {"health_check", "help"}
    with pytest.raises(ValueError, match="authentication"):
        Access(Application(service={"host": "0.0.0.0"}))
    assert {
        b["properties"]["action"]["const"] for b in ManageJobsRequest.schema(["get", "list"])["oneOf"]
    } == {"get", "list"}


def test_workspace_and_durable_retention(tmp_path, monkeypatch):
    paths = Paths.resolve("demo", "workspace", tmp_path)
    assert paths.daemon == tmp_path / "workspace" / "daemon"
    assert paths.logs.parent == tmp_path / "logs"
    paths.daemon.mkdir(parents=True)
    path = paths.daemon / "state.db"
    store = Store(path)
    tasks = store.tasks
    record = {"task_id": "x", "owner": "test", "name": "a", "state": "running"}
    tasks.insert("req", "hash", record, {}, True, 30 * 86400)
    with pytest.raises(FlowError, match="protected_task"):
        tasks.delete("x")
    tasks.save(record, state="succeeded")
    store.pause("ticker", True)
    store.close()
    store = Store(path)
    try:
        tasks = store.tasks
        assert "ticker" in store.paused()
        restored = tasks.lookup("req")
        assert restored is not None
        assert restored["state"] == "succeeded"
        import time

        future = time.time() + 10 * 86400
        monkeypatch.setattr(time, "time", lambda: future)
        assert not tasks.candidates(7, 5)
        tasks.acknowledge("x")
        assert tasks.candidates(7, 5) == ["x"]
        tasks.delete("x")
        with pytest.raises(FlowError, match="task_deleted"):
            tasks.lookup("req")
    finally:
        store.close()


def test_gpu_shared_memory(monkeypatch):
    import plistlib
    from types import SimpleNamespace

    card = {
        "IOClass": "AGXAccelerator",
        "model": "Test",
        "PerformanceStatistics": {"Device Utilization %": 25, "In use system memory": 1234},
    }
    monkeypatch.setattr(
        apple.subprocess, "run", lambda *a, **kw: SimpleNamespace(stdout=plistlib.dumps([card]))
    )
    status, devices, _ = apple.collect()
    assert status == "ok"
    assert devices is not None
    assert devices[0]["usage_percent"] == 25
    assert devices[0]["shared_memory_used_bytes"] == 1234
    assert devices[0]["total_bytes"] is None
