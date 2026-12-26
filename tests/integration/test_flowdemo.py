"""Exercise FlowDemo through the SDK, CLI, HTTP and MCP."""

import asyncio
from importlib import import_module
from pathlib import Path

from fastmcp import Client

DEMO = Path(__file__).parents[2] / "flowdemo"
ARGS = {"name": "Flow"}


def check_greeting(response):
    assert response["success"]
    assert response["answer"] == "Hello, Flow!"
    assert response["metadata"]["job"] == "greet"


async def test_embedded_demo(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(DEMO))
    async with import_module("flowdemo").FlowDemo(launch=tmp_path) as app:
        check_greeting((await app.call("greet", **ARGS)).model_dump())
        assert (await app.call("greet")).answer == "Hello, flowllm!"
        assert not (await app.call("greet", name="")).success
        assert not (await app.call("greet", language="unknown")).success
        assert (await app.call("greet", language="zh", **ARGS)).answer == "你好，Flow！"  # noqa: RUF001


async def check_mcp(url):
    async with Client(url) as client:
        assert {tool.name for tool in await client.list_tools()} == {
            "version",
            "help",
            "health_check",
            "build_skill",
            "greet",
            "languages",
        }
        result = await client.call_tool("greet", ARGS)
        check_greeting(result.structured_content)
        languages = await client.call_tool("languages", {})
        assert languages.structured_content is not None
        assert languages.structured_content["answer"] == ["en", "zh"]


def test_demo_across_interfaces(serve, tmp_path):
    with serve(
        DEMO,
        "from flowdemo import main; main()",
        service={"web": {"enabled": True, "auth": {"type": "anonymous"}}},
    ) as (http, cli, _):
        check_greeting(cli("run", "greet", "name=Flow"))
        assert http.get("/").status_code == 200
        assert http.get("/assets/demo.js").status_code == 200
        assert http.post("/api/greet", json=ARGS).json()["answer"] == "Hello, Flow!"
        check_greeting(cli("greet", "name=Flow"))
        check_greeting(http.post("/jobs/greet", json=ARGS).json())
        invalid = http.post("/jobs/greet", json={"typo": "Flow"})
        assert invalid.status_code == 422
        assert invalid.json()["metadata"]["error"]["code"] == "invalid_request"
        asyncio.run(check_mcp(str(http.base_url.join("/mcp"))))

        local = cli("run", "build_skill", "language=zh", "--output", "local/SKILL.md")
        guide = (tmp_path / local["answer"]).read_text()
        assert "按姓名用中文或英文问候用户" in guide
        assert "flowdemo greet name=Flow" in guide
        assert "调用 `greet`" in guide
        assert '`{"name": "Flow"}`' in guide

        remote = cli("build_skill", "language=zh", "--output", "remote/SKILL.md")
        published = (tmp_path / remote["answer"]).read_text()
        assert published == http.post("/jobs/build_skill", json={"language": "zh"}).json()["answer"]
        assert "flowdemo greet" in published
        assert "name=Flow" not in published
