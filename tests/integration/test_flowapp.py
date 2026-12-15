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
    demo = Path(__file__).parent
    monkeypatch.syspath_prepend(str(demo))
    app_type = import_module("sample_app").Sample
    config = {
        "jobs": {
            "demo": {"steps": [{"backend": "greet"}], "enable_serve": True, "description_zh": "问候用户"}
        },
        "service": {"mcp": {"jobs": ["demo"]}},
    }
    (tmp_path / "demo.yaml").write_text(json.dumps(config), encoding="utf-8")
    args = {"name": "Flow"}
    async with app_type(launch=tmp_path, **config) as app:
        embedded = (await app.call("demo", **args)).model_dump()
        assert (await app.call("demo", name=" Ada ")).answer == "Hello, Ada!"
        assert not (await app.call("demo", name="")).success

    async with app_type(
        launch=tmp_path, jobs={"demo": {"steps": [{"backend": "greet"}], "enabled": False}}
    ) as app:
        doc = (await app.call("build_skill")).answer
        assert "sample demo" not in doc
        assert "## `demo`" not in doc

    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    url = f"http://127.0.0.1:{port}"
    paths = [str(demo), str(Path(flowllm.__file__).parents[1])]
    env = dict(os.environ, FLOWLLM_URL=url, PYTHONPATH=os.pathsep.join(paths))
    env.pop("FLOWLLM_TOKEN", None)
    command = [
        sys.executable,
        "-c",
        "from sample_app import Sample; from flowllm import run_cli; run_cli(Sample)",
    ]

    async def launch(*argv):
        return await asyncio.create_subprocess_exec(
            *command, *argv, "config=demo.yaml", cwd=tmp_path, env=env, stdout=asyncio.subprocess.PIPE
        )

    build = await launch("build", "skill", "language=zh")
    stdout, _ = await asyncio.wait_for(build.communicate(), 15)
    assert build.returncode == 0
    skill = (tmp_path / json.loads(stdout)["answer"]).read_text(encoding="utf-8")
    assert "问候用户" in skill
    assert "MCP `demo`" in skill
    assert "`name: string`" in skill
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
            assert (await http.post("/demo", json={})).status_code == 422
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
