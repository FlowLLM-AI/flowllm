"""Exercise the same application with the real CLI, service and embedded SDK."""

import asyncio
import json
import os
import socket
import sys
from importlib import import_module
from pathlib import Path

import httpx
from fastmcp import Client

import flowllm


async def test_demo_across_interfaces(tmp_path, monkeypatch):
    demo = Path(__file__).parents[2] / "docs" / "flowapp"
    monkeypatch.syspath_prepend(str(demo))
    app_type = import_module("flowapp").FlowApp
    args = {"name": "Flow"}
    async with app_type(launch=tmp_path) as app:
        embedded = (await app.call("demo", **args)).model_dump()
        assert (await app.call("demo")).answer == "Hello, flowllm!"
        assert not (await app.call("demo", name="")).success
        guide = await app.call("build_skill")
        assert "flowapp demo name=Flow" in guide.answer
        assert "`name?: string`" in guide.answer

    async with app_type(launch=tmp_path, jobs={"demo": {"enabled": False}}) as app:
        doc = (await app.call("build_skill")).answer
        assert "flowapp demo" not in doc
        assert "## `demo`" not in doc

    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    url = f"http://127.0.0.1:{port}"
    paths = [str(demo), str(Path(flowllm.__file__).parents[1])]
    env = dict(os.environ, FLOWLLM_URL=url, PYTHONPATH=os.pathsep.join(paths))
    env.pop("FLOWLLM_TOKEN", None)
    command = [sys.executable, "-c", "from flowapp import main; main()"]

    async def launch(*argv):
        return await asyncio.create_subprocess_exec(
            *command, *argv, cwd=tmp_path, env=env, stdout=asyncio.subprocess.PIPE
        )

    build = await launch("build", "skill", "language=zh")
    stdout, _ = await asyncio.wait_for(build.communicate(), 15)
    assert build.returncode == 0
    skill = (tmp_path / json.loads(stdout)["answer"]).read_text(encoding="utf-8")
    assert "按姓名问候用户" in skill
    assert "flowapp demo name=Flow" in skill
    assert "MCP `demo`" in skill
    assert "`name?: string`" in skill
    assert "MCP `help`" not in skill
    process = await launch("start", f"service.port={port}")
    try:
        async with httpx.AsyncClient(base_url=url, trust_env=False) as http:
            async with asyncio.timeout(30):
                while True:
                    assert process.returncode is None
                    try:
                        if (await http.post("/health_check")).json()["answer"]["ready"]:
                            break
                    except httpx.TransportError:
                        pass
                    await asyncio.sleep(0.1)
            assert (await http.post("/build_skill")).status_code == 404
            response = (await http.post("/demo", json=args)).json()
            assert (await http.post("/demo", json={})).json()["answer"] == "Hello, flowllm!"
            invalid = await http.post("/demo", json={"typo": "Flow"})
            assert invalid.status_code == 422
            assert invalid.json()["metadata"]["error"]["code"] == "invalid_request"
        cli = await launch("demo", "name=Flow")
        stdout, _ = await asyncio.wait_for(cli.communicate(), 15)
        assert cli.returncode == 0
        remote = json.loads(stdout)
        async with Client(url + "/mcp") as client:
            assert [tool.name for tool in await client.list_tools()] == ["demo"]
            result = await client.call_tool("demo", args)
            assert result.structured_content is not None
        for data in (embedded, remote, response, result.structured_content):
            assert data["success"] is True
            assert data["answer"] == "Hello, Flow!"
            assert data["metadata"]["job"] == "demo"
    finally:
        if process.returncode is None:
            process.terminate()
            await asyncio.wait_for(process.wait(), 15)
