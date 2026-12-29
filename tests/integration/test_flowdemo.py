"""Exercise FlowDemo through the SDK, CLI, HTTP and MCP."""

import asyncio
import re
import subprocess
import sys
from pathlib import Path

import pytest
from fastmcp import Client

from flowdemo import FlowDemo
from flowllm import FlowLLM, Response
from flowllm.clients import HttpServiceClient, MCPServiceClient, ServiceClientSettings

ARGS = {"name": "Flow"}


def check_greeting(response):
    assert response["success"]
    assert response["answer"] == "Hello, Flow!"
    assert response["metadata"]["job"] == "greet"


async def test_embedded_demo(tmp_path):
    async with FlowDemo(launch=tmp_path) as app:
        check_greeting((await app.call("greet", **ARGS)).model_dump())
        assert (await app.call("greet")).answer == "Hello, flowllm!"
        assert not (await app.call("greet", name="")).success
        assert not (await app.call("greet", language="unknown")).success
        assert (await app.call("greet", language="zh", **ARGS)).answer == "你好，Flow！"  # noqa: RUF001


@pytest.mark.parametrize("name", ["flowdemo", "flowllm"])
def test_news_import_boundaries(tmp_path, name):
    subprocess.run(
        [
            sys.executable,
            "-c",
            """
import sys
from pathlib import Path
if sys.argv[1] == "flowllm":
    from flowllm import FlowLLM as Host
else:
    from flowdemo import FlowDemo as Host

assert "news_report" not in Host.plan({}).config.jobs
assert "flowdemo.plugins.news" not in sys.modules
if sys.argv[1] == "flowllm":
    assert "flowdemo" not in sys.modules
plan = Host.plan({"plugins": ["news"]})
assert plan.plugins.loaded["news"]["module"] == "flowdemo.plugins.news"
assert "flowdemo.plugins.news" in sys.modules
if sys.argv[1] == "flowllm":
    assert "flowdemo.core" not in sys.modules
""",
            name,
        ],
        check=True,
        cwd=tmp_path,
    )


@pytest.mark.parametrize("language", ["en", "zh"])
def test_documented_news_override_keeps_host_defaults(tmp_path, language):
    guide = Path(__file__).resolve().parents[2] / "docs" / language / "developers/plugins.md"
    examples = re.findall(r"```yaml\n(.*?)```", guide.read_text(encoding="utf-8"), re.DOTALL)
    (override,) = [block for block in examples if "extends:" in block and "news_report:" in block]
    config = tmp_path / "private-news.yaml"
    config.write_text(override, encoding="utf-8")

    for host, defaults in ((FlowDemo, {"greet", "languages"}), (FlowLLM, {"machine_status"})):
        jobs = host.plan({"config": str(config)}).config.jobs
        assert defaults <= jobs.keys()
        assert jobs["news_report"].enabled
        assert not jobs["news_report"].expose


@pytest.mark.parametrize("host", [FlowDemo, FlowLLM])
async def test_both_hosts_can_select_news(tmp_path, host):
    assert "news_report" not in host.plan({}).config.jobs
    async with host(launch=tmp_path, plugins=["news"]) as app:
        assert set(app.plugins.loaded) == {"news"}
        result = await app.call("news_report", sources=["A", "B", "A"])
        assert result.success
        assert result.answer == {"A": 2, "B": 1}
        if host is FlowDemo:
            check_greeting((await app.call("greet", **ARGS)).model_dump())


@pytest.mark.parametrize("name", ["flowdemo", "flowllm"])
def test_news_across_interfaces(serve, name):
    token = "news-test"
    request = {"sources": ["A", "B", "A"]}
    expected = {"A": 2, "B": 1}
    with serve(name, 'plugins=["news"]', token=token) as (http, cli):
        assert cli("news_report", 'sources=["A","B","A"]')["answer"] == expected
        assert http.post("/jobs/news_report", json=request).json()["answer"] == expected

        async def check_tools():
            async with Client(str(http.base_url.join("/mcp")), auth=token) as client:
                result = await client.call_tool("news_report", request)
                assert result.structured_content is not None
                assert result.structured_content["answer"] == expected

        asyncio.run(check_tools())


async def check_clients(root):
    expected = {"version", "help", "health_check", "greet", "languages"}
    settings = ServiceClientSettings(url=root, token_env="FLOWDEMO_CLIENT_TOKEN")
    async with HttpServiceClient(settings=settings) as http:
        assert {item["name"] for item in await http.list_actions()} == expected
        check_greeting((await http.call("greet", **ARGS)).model_dump())
        (done,) = [chunk async for chunk in http.stream("greet", **ARGS)]
        assert done.event == "done"
        assert isinstance(done.data, Response)
        check_greeting(done.data.model_dump())

    settings = ServiceClientSettings(url=root + "/mcp", token_env="FLOWDEMO_CLIENT_TOKEN")
    async with MCPServiceClient(settings=settings) as mcp:
        assert set(await mcp.list_actions()) == expected
        result = await mcp.call("greet", **ARGS)
        assert result.content
        check_greeting(result.structured_content)
        languages = await mcp.call("languages")
        assert languages.structured_content is not None
        assert languages.structured_content["answer"] == ["en", "zh"]


@pytest.mark.parametrize("options", [(), ("service.token_env=DEMO_TOKEN",)])
def test_demo_across_interfaces(serve, tmp_path, options, monkeypatch):
    token = "demo-token"
    monkeypatch.setenv("FLOWDEMO_CLIENT_TOKEN", token)
    with serve(
        "flowdemo",
        *options,
        "service.web.enabled=true",
        token=token,
    ) as (http, cli):
        assert http.get("/", auth=("studio", token)).status_code == 200
        assert http.post("/jobs/health_check").status_code == 200
        check_greeting(cli("run", "greet", "name=Flow"))
        assert http.get("/").status_code == 200
        assert http.get("/assets/demo.js").status_code == 200
        check_greeting(cli("greet", "name=Flow"))
        check_greeting(http.post("/jobs/greet", json=ARGS).json())
        invalid = http.post("/jobs/greet", json={"typo": "Flow"})
        assert invalid.status_code == 422
        assert invalid.json()["metadata"]["error"]["code"] == "invalid_request"
        asyncio.run(check_clients(str(http.base_url).rstrip("/")))

        local = cli("run", "help", "name=greet")
        remote = cli("help", "name=greet")
        assert local["answer"] == remote["answer"]
        assert cli("greet", "name=Flow", "--output", "greeting.txt")["success"]
        assert (tmp_path / "greeting.txt").read_text() == "Hello, Flow!"
