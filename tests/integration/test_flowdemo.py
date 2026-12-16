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


def check_skill_excerpt(language, guide):
    path = Path(__file__).parents[2] / "docs" / language / "getting-started" / "03-skill.md"
    excerpt = path.read_text(encoding="utf-8").split("```markdown\n")[1].split("```")[0]
    assert excerpt.strip() in guide


async def test_demo_across_interfaces(tmp_path, monkeypatch):
    demo = Path(__file__).parents[2] / "flowdemo"
    monkeypatch.syspath_prepend(str(demo))
    app_type = import_module("flowdemo").FlowDemo
    args = {"name": "Flow"}
    async with app_type(launch=tmp_path) as app:
        embedded = (await app.call("greet", **args)).model_dump()
        assert (await app.call("greet")).answer == "Hello, flowllm!"
        assert not (await app.call("greet", name="")).success
        assert not (await app.call("greet", language="unknown")).success
        assert (await app.call("languages")).answer == ["en", "zh"]
        assert (await app.call("greet", language="zh", **args)).answer == "你好，Flow！"  # noqa: RUF001
        guide = await app.call("build_skill")
        check_skill_excerpt("en", guide.answer)
        assert "flowdemo greet name=Flow" in guide.answer
        assert '| `name` | string | No | `"flowllm"` |' in guide.answer
        assert "flowdemo languages" in guide.answer
        assert '| `language` | en / zh | No | `"en"` |' in guide.answer
        assert guide.metadata["jobs"] == 6
        assert "List the language codes accepted by greet." in guide.answer
        assert guide.answer.index("### `flowdemo greet") < guide.answer.index("### `flowdemo version")

    async with app_type(launch=tmp_path, jobs={"greet": {"enabled": False}}) as app:
        doc = (await app.call("build_skill")).answer
        assert "flowdemo greet" not in doc
        assert "flowdemo languages" in doc
        assert "`languages`" in doc.split("## MCP access")[1]
        assert "name=Flow" not in doc

    async with app_type(launch=tmp_path, service={"mcp": {"enabled": False}}) as app:
        doc = (await app.call("build_skill")).answer
        assert "flowdemo greet name=Flow" in doc
        assert "## MCP" not in doc

    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    url = f"http://127.0.0.1:{port}"
    paths = [str(demo), str(Path(flowllm.__file__).parents[1])]
    env = dict(os.environ, FLOWLLM_URL=url, PYTHONPATH=os.pathsep.join(paths))
    env.pop("FLOWLLM_TOKEN", None)
    command = [sys.executable, "-c", "from flowdemo import main; main()"]

    async def launch(*argv):
        return await asyncio.create_subprocess_exec(
            *command, *argv, cwd=tmp_path, env=env, stdout=asyncio.subprocess.PIPE
        )

    local = await launch("start", "job=greet", "name=Flow")
    stdout, _ = await asyncio.wait_for(local.communicate(), 15)
    assert local.returncode == 0
    assert json.loads(stdout)["answer"] == "Hello, Flow!"

    build = await launch("start", "job=build_skill", "language=zh", "--output", "skills/flowdemo/SKILL.md")
    stdout, _ = await asyncio.wait_for(build.communicate(), 15)
    assert build.returncode == 0
    assert json.loads(stdout)["answer"] == "skills/flowdemo/SKILL.md"
    skill = (tmp_path / "skills/flowdemo/SKILL.md").read_text(encoding="utf-8")
    check_skill_excerpt("zh", skill)
    assert "按姓名用中文或英文问候用户" in skill
    assert "flowdemo greet name=Flow" in skill
    assert '| `name` | string | 否 | `"flowllm"` |' in skill
    mcp = skill.split("## MCP 接入")[1]
    assert "调用 `greet`" in mcp
    assert '`{"name": "Flow"}`' in mcp
    assert "help" not in mcp
    assert "Python SDK" not in skill
    assert "POST /" not in skill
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
            http_skill = (await http.post("/build_skill", json={"language": "zh"})).json()
            assert http_skill["success"]
            assert "flowdemo greet" in http_skill["answer"]
            assert "name=Flow" not in http_skill["answer"]
            remote_skill = await launch("build_skill", "language=zh", "--output", "remote/SKILL.md")
            stdout, _ = await asyncio.wait_for(remote_skill.communicate(), 15)
            assert remote_skill.returncode == 0
            assert json.loads(stdout)["answer"] == "remote/SKILL.md"
            assert (tmp_path / "remote/SKILL.md").read_text() == http_skill["answer"]
            response = (await http.post("/greet", json=args)).json()
            assert (await http.post("/greet", json={})).json()["answer"] == "Hello, flowllm!"
            invalid = await http.post("/greet", json={"typo": "Flow"})
            assert invalid.status_code == 422
            assert invalid.json()["metadata"]["error"]["code"] == "invalid_request"
        cli = await launch("greet", "name=Flow")
        stdout, _ = await asyncio.wait_for(cli.communicate(), 15)
        assert cli.returncode == 0
        remote = json.loads(stdout)
        async with Client(url + "/mcp") as client:
            assert {tool.name for tool in await client.list_tools()} == {"greet", "languages"}
            languages = await client.call_tool("languages", {})
            assert languages.structured_content is not None
            assert languages.structured_content["answer"] == ["en", "zh"]
            result = await client.call_tool("greet", args)
            assert result.structured_content is not None
        for data in (embedded, remote, response, result.structured_content):
            assert data["success"] is True
            assert data["answer"] == "Hello, Flow!"
            assert data["metadata"]["job"] == "greet"
    finally:
        if process.returncode is None:
            process.terminate()
            await asyncio.wait_for(process.wait(), 15)
