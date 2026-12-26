import plistlib
import subprocess
import sys
from unittest.mock import patch

import pytest

from flowllm import Application, __version__
from flowllm.builtin.config import DEFAULT
from flowllm.components.machine.gpu import apple
from flowllm.config import ServiceConfig, resource
from flowllm.core import Caller
from flowllm.core.access.policy import current_caller
from flowllm.schema import MCPConfig
from flowllm.services import Access


def test_embedded_app_leaves_servers_and_probes_unloaded():
    # The test runner itself has already imported service dependencies.
    subprocess.run(
        [
            sys.executable,
            "-c",
            """
import sys
from flowllm import Application, services

assert not {"flowllm.components.machine", "flowllm.components.client", "flowllm.components.daemon_client"} & sys.modules.keys()
assert "HttpService" in dir(services)
Application()
deferred = {"croniter", "fastapi", "fastmcp", "httpx", "jsonschema", "psutil", "uvicorn",
            "flowllm.daemon", "flowllm.components.machine.gpu"}
assert not (unexpected := deferred & sys.modules.keys()), unexpected
""",
        ],
        check=True,
    )


async def test_version_job_reports_framework_version():
    async with Application() as app:
        response = await app.call("version")
        assert response.answer == response.metadata["framework_version"] == __version__


def test_builtin_jobs_are_private_unless_published():
    public = {"help", "version", "health_check", "build_skill"}
    operations = {"machine_status", "manage_components", "manage_jobs", "manage_plugins"}
    assert Application().config.jobs.keys() == public
    assert Application(presets=["operations"]).config.jobs.keys() == public | operations
    managed = Application.plan({"presets": ["operations"]}, managed=True).config
    assert managed.jobs.keys() == public | operations | {"manage_task", "manage_service"}
    assert {name for name, job in managed.jobs.items() if job.expose} == public


def test_management_jobs_follow_the_same_publication_rules():
    jobs = {
        "manage_service": {"expose": True},
        "manage_task": {"expose": True, "enabled": False},
        "manage_plugins": {"expose": True},
    }
    plan = Application.plan({"presets": ["operations"], "jobs": jobs}, managed=True)
    routes = plan.explain()
    assert "manage_service" in routes["http"]
    assert "manage_plugins" in routes["http"]
    assert "manage_task" not in routes["http"]
    assert routes["mcp"] == routes["http"]
    assert "manage_service" not in plan.explain("public")["mcp"]
    with pytest.raises(ValueError, match="manage_service"):
        Application.plan(
            {
                "jobs": jobs,
                "presets": ["operations"],
                "access": {"roles": {"reader": {"jobs": {"manage_service": {}}}}},
            },
            managed=True,
        )


def test_framework_presets_can_be_enabled_and_overridden(monkeypatch):
    defaults = resource(DEFAULT)
    defaults["presets"] = ["operations"]
    monkeypatch.setattr(
        "flowllm.config.plan.resource", lambda ref: defaults if ref == DEFAULT else resource(ref)
    )
    assert "machine_status" in Application().config.jobs
    assert "machine_status" not in Application(presets=[]).config.jobs


def test_service_configuration_and_client_urls():
    with pytest.raises(ValueError, match=r"service\.backend"):
        Application(service={"backend": "mcp"})
    assert ServiceConfig().client_url == "http://127.0.0.1:8080"
    assert ServiceConfig(host="0.0.0.0", port=9090).client_url == "http://127.0.0.1:9090"
    for host in ("::", "::1", "[::1]"):
        assert ServiceConfig(host=host).client_url == "http://[::1]:8080"


def test_mcp_names_are_literal_and_scoped_to_the_transport():
    mcp = MCPConfig(prefix="demo.v1-")
    assert mcp.tool_name("demo") == "demo.v1-demo"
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
            denied = await app.call("machine_status", sections=["disk"])
            assert denied.metadata["error"]["code"] == "forbidden"
            assert set((await app.call("machine_status")).answer["sections"]) == {"memory"}
    finally:
        current_caller.reset(token)


def test_public_routes_and_local_only(monkeypatch):
    monkeypatch.delenv("FLOWLLM_TOKEN", raising=False)
    app = Application(
        presets=["operations"],
        jobs={"manage_jobs": {"expose": True}},
        access={"roles": {"public": {"jobs": {"health_check": {}, "help": {}, "build_skill": {}}}}},
    )
    public = Access(app).authenticate({}, "http")
    assert set(app.job_manager.public(public)) == {"health_check", "help", "build_skill"}
    with pytest.raises(ValueError, match="authentication"):
        Access(Application(service={"host": "0.0.0.0"}))


def test_apple_gpu_does_not_count_shared_memory_as_dedicated():
    stats = {"Device Utilization %": 25, "In use system memory": 1234}
    card = {"IOClass": "AGXAccelerator", "PerformanceStatistics": stats}
    with patch.object(apple.subprocess, "run") as probe:
        probe.return_value.stdout = plistlib.dumps([card])
        status, devices, _ = apple.collect()
    assert status == "ok"
    assert devices is not None
    assert devices[0]["usage_percent"] == 25
    assert devices[0]["shared_memory_used_bytes"] == 1234
    assert devices[0]["total_bytes"] is None
