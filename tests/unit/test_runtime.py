import plistlib
import subprocess
import sys
from unittest.mock import patch

import pytest

from flowllm import Application, __version__
from flowllm.app.components.machine.gpu import apple
from flowllm.app.config import ServiceConfig
from flowllm.app.schema import MCPConfig
from flowllm.app.services import Access


def test_embedded_app_leaves_servers_and_probes_unloaded():
    # The test runner itself has already imported service dependencies.
    subprocess.run(
        [
            sys.executable,
            "-c",
            """
import sys
from flowllm import Application
from flowllm.app import services

assert not {"flowllm.app.components.machine", "flowllm.app.components.client", "flowllm.app.components.daemon_client"} & sys.modules.keys()
assert "HttpService" in dir(services)
Application()
deferred = {"croniter", "fastapi", "fastmcp", "httpx", "jsonschema", "psutil", "uvicorn",
            "flowllm.app.daemon", "flowllm.app.components.machine.gpu"}
assert not (unexpected := deferred & sys.modules.keys()), unexpected
""",
        ],
        check=True,
    )


async def test_version_job_reports_framework_version():
    async with Application() as app:
        response = await app.call("version")
        assert response.answer == response.metadata["framework_version"] == __version__


def test_management_jobs_are_managed_and_private():
    from flowllm import FlowLLM

    class Other(Application):
        app_name = "other"

    assert Application.app_name != FlowLLM.app_name
    assert Other.defaults is None
    assert Other.logo == ""
    assert Other.plugin_group == "flowllm.plugins"
    assert set(Application.plan({}).explain()["http"]) == {"help", "version", "health_check"}
    assert "manage_service" not in Application().config.jobs
    plan = Application.plan({"jobs": {"builtin.manage_service": {"expose": True}}}, managed=True)
    assert "manage_service" in plan.explain()["http"]
    assert "manage_task" not in plan.explain()["http"]
    assert "manage_task" in plan.config.jobs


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


def test_only_loopback_permits_an_empty_token(monkeypatch):
    monkeypatch.delenv("FLOWLLM_TOKEN", raising=False)
    with pytest.raises(ValueError, match="authentication"):
        Access(Application(service={"host": "0.0.0.0"}))
    assert Access(Application()).authenticate({}, "http").protocol == "http"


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
