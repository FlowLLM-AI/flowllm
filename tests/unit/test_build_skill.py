import asyncio
from pathlib import Path

import pytest
import yaml
from httpx import ASGITransport, AsyncClient

from flowllm import Application, AppSpec, FlowError
from flowllm.config import resource
from flowllm.core import Caller
from flowllm.services import HttpService
from flowllm.services.cli import cli


class Example(Application):
    spec = AppSpec("My_App", "1.0.0")


def test_english_presets_and_chinese_job_descriptions():
    _, cfg, _ = Application.plan({"presets": ["operations"]}, managed=True)
    assert all(job.description and not job.description_zh for job in cfg.jobs.values())
    assert set(resource("flowllm.builtin:skill/zh.yaml")["jobs"]) == set(cfg.jobs)


async def test_skill_connection_uses_current_publication_and_listener(monkeypatch):
    monkeypatch.setenv("FLOWLLM_URL", "http://private.example")
    monkeypatch.setenv("FLOWLLM_TOKEN", "private-token")
    service = {"host": "::1", "port": 9001, "mcp": {"path": "/tools", "prefix": "test_"}}
    async with Example(service=service) as app:
        doc = (await app.call("build_skill")).answer
        assert "Streamable HTTP at `http://[::1]:9001/tools`" in doc
        assert "MCP `test_version`" in doc
        assert "`My_App JOB key=value`" in doc
        assert "private" not in doc

    async with Example(service={"mcp": {"jobs": []}}) as app:
        doc = (await app.call("build_skill", language="zh")).answer
        assert "## 接入方式" in doc
        assert "**CLI**" in doc
        assert "MCP" not in doc

    async with Example(service={"jobs": []}) as app:
        doc = (await app.call("build_skill")).answer
        assert "**CLI**" not in doc
        assert "http://" not in doc
        assert "My_App start" not in doc


async def test_skill_version_is_opt_in_and_exact_templates_win():
    templates = {"$version": {"en": "Current release $version"}}
    async with Example(skill={"templates": templates}) as app:
        response = await app.call("build_skill")
        assert response.metadata["version"] == app.spec.version
        assert f"# {app.spec.app_name}\n" in response.answer
        assert f"Current release {app.spec.version}" in response.answer
    templates[Example.spec.version] = {"en": "Specific release"}
    async with Example(skill={"templates": templates}) as app:
        text = (await app.call("build_skill")).answer
        assert "Specific release" in text
        assert "Current release" not in text
        assert app.spec.version not in text


async def test_skill_language_version_and_enabled_jobs(tmp_path, monkeypatch):
    monkeypatch.setenv("FLOWLLM_TOKEN", "private-token")
    steps = [{"backend": "version_step"}]
    async with Example(
        launch=tmp_path,
        presets=["operations"],
        skill={
            "language": "zh",
            "templates": {
                "1.0.0": {"en": "Use $app $version", "zh": "使用 $app $version"},
                "2.0.0": {"zh": "future release"},
            },
        },
        jobs={
            "version": {"enabled": False},
            "private_data": {"steps": steps, "description": "English fallback."},
            "ticks": {"backend": "cron", "cron": "0 * * * *", "cron_steps": steps},
            "watch": {"backend": "background", "steps": steps},
            "feed": {"backend": "stream", "steps": steps, "enable_serve": True},
        },
        service={"mcp": {"prefix": "demo_", "jobs": ["feed", "help"]}},
    ) as app:
        reply = await app.call("build_skill")
        assert reply.success
        doc = reply.answer
        assert yaml.safe_load(doc.split("---", 2)[1])["name"] == "my-app"
        assert "使用 My_App 1.0.0" in doc
        assert "查看主机资源占用。" in doc
        assert "future release" not in doc
        assert "## `version`" not in doc
        assert "private-token" not in doc
        assert "English fallback." in doc
        assert "POST /private_data" not in doc
        assert doc.count("自动运行") == 2
        assert "POST /ticks" not in doc
        assert "POST /feed" in doc
        assert "MCP `demo_feed`" not in doc
        assert "MCP `demo_help`" in doc
        assert "MCP `demo_health_check`" not in doc
        assert "action=pause, name: string, expected_worker_id: string" in doc
        assert doc == (await app.call("build_skill")).answer
        assert "Use My_App 1.0.0" in (await app.call("build_skill", language="en")).answer
        assert not (await app.call("build_skill", language="fr")).success
        assert not (await app.call("build_skill", output="../bad")).success
    assert not list(tmp_path.iterdir())


async def test_build_skill_uses_caller_scope_and_action_schemas():
    scope = Caller("reader", {"build_skill": {}, "manage_jobs": {"actions": ["get"]}})
    async with Application(scope=scope, presets=["operations"]) as app:
        doc = (await app.call("build_skill")).answer
        assert "action=get" in doc
        assert "action=pause" not in doc
        assert "health_check" not in doc
        assert "manage_components" not in doc


async def test_build_skill_remote_requires_publication(monkeypatch):
    monkeypatch.delenv("FLOWLLM_TOKEN", raising=False)
    async with (
        Application(
            jobs={"build_skill": {"enable_serve": True}},
            presets=["operations"],
            service={"jobs": ["build_skill", "help"], "mcp": {"enabled": False}},
        ) as app,
        AsyncClient(transport=ASGITransport(app=HttpService(app).api), base_url="http://test") as c,
    ):
        response = await c.post("/build_skill")
        doc = response.json()["answer"]
        assert "POST /help" in doc
        assert "http://127.0.0.1" not in doc
        assert "MCP `help`" not in doc
        assert "manage_jobs" not in doc
        assert "health_check" not in doc
        assert (await c.post("/build_skill", json={"output": "/tmp"})).status_code == 422


def test_local_skill_output_and_protection(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    config = Path("config.yaml")
    config.write_text("skill:\n  language: zh\n  templates:\n    '2': {zh: wrong-version}\n")
    args = ["build", "skill", "config=config.yaml"]
    response = asyncio.run(cli(Example, args))
    assert isinstance(response, dict)
    assert response["metadata"]["job"] == "build_skill"
    path = Path(response["answer"])
    assert path == Path("skills/my-app/SKILL.md")
    first = path.read_text()
    assert "wrong-version" not in first
    assert "无参数" in first
    asyncio.run(cli(Example, [*args, "language=en"]))
    assert "No arguments" in path.read_text()
    assert list(Path("skills").glob("*/SKILL.md")) == [path]
    path.write_text("handwritten")
    with pytest.raises(FlowError, match="Preserving"):
        asyncio.run(cli(Example, args))
    assert path.read_text() == "handwritten"
    asyncio.run(cli(Example, [*args, "output=other"]))
    assert (tmp_path / "other/my-app/SKILL.md").read_text() == first
    disabled = asyncio.run(cli(Example, [*args, "jobs.build_skill.enabled=false"]))
    assert isinstance(disabled, dict)
    assert disabled["metadata"]["error"]["code"] == "not_found"
