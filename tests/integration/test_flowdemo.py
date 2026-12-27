"""Exercise FlowDemo through the SDK, CLI, HTTP and MCP."""

import asyncio
from importlib import import_module
from pathlib import Path

import pytest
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


async def check_mcp(url, token):
    async with Client(url, auth=token) as client:
        assert {tool.name for tool in await client.list_tools()} == {
            "version",
            "help",
            "health_check",
            "greet",
            "languages",
        }
        result = await client.call_tool("greet", ARGS)
        check_greeting(result.structured_content)
        languages = await client.call_tool("languages", {})
        assert languages.structured_content is not None
        assert languages.structured_content["answer"] == ["en", "zh"]


@pytest.mark.parametrize("token_env", ["FLOWLLM_TOKEN", "DEMO_TOKEN"])
def test_demo_across_interfaces(serve, tmp_path, token_env):
    token = "demo-token"
    with serve(
        DEMO,
        "from flowdemo import main; main()",
        extends=["default"],
        token=token,
        service={"token_env": token_env, "web": {"enabled": True}, "mcp": {"enabled": True}},
    ) as (http, cli, _):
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
        asyncio.run(check_mcp(str(http.base_url.join("/mcp")), token))

        local = cli("run", "help", "name=greet")
        remote = cli("help", "name=greet")
        assert local["answer"] == remote["answer"]
        assert cli("greet", "name=Flow", "--output", "greeting.txt")["success"]
        assert (tmp_path / "greeting.txt").read_text() == "Hello, Flow!"
