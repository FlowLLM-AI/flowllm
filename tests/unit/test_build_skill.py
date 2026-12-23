import json
import shlex

import pytest
import yaml
from httpx import ASGITransport, AsyncClient

from flowllm import Application, AppSpec
from flowllm.config import parse
from flowllm.core import Caller
from flowllm.services import HttpService
from flowllm.services.cli import cli


class Example(Application):
    spec = AppSpec("My_App", "1.0.0")


async def test_local_guide_uses_listener_and_published_jobs(monkeypatch):
    monkeypatch.setenv("FLOWLLM_URL", "http://private.example")
    monkeypatch.setenv("FLOWLLM_TOKEN", "private-token")
    steps = [{"backend": "version_step"}]
    jobs = {
        "version": {"enabled": False},
        "private_data": {"steps": steps},
        "manage_jobs": {"exposure": "http"},
        "ticks": {"steps": steps},
        "watch": {"steps": steps},
        "feed": {"mode": "stream", "steps": steps, "exposure": "http"},
    }
    mcp = {"path": "/tools", "prefix": "demo_"}
    service = {"host": "::1", "port": 9001, "mcp": mcp}
    async with Example(presets=["operations"], jobs=jobs, service=service) as app:
        doc = (await app.call("build_skill")).answer
        assert yaml.safe_load(doc.split("---", 2)[1])["name"] == "my-app"
        assert doc.index("My_App feed") < doc.index("My_App manage_jobs") < doc.index("## MCP access")
        assert "[DONE]" in doc
        assert "`action=pause` | `name` (string), `expected_worker_id` (string)" in doc
        assert "http://[::1]:9001/tools" in doc
        assert "`help` → `demo_help`" in doc
        assert "private.example" not in doc
        assert "private-token" not in doc
        for hidden in ("My_App version", "private_data", "ticks", "watch", "demo_feed"):
            assert hidden not in doc


async def test_empty_publication_omits_connection_instructions():
    async with Example(jobs={name: {"exposure": "internal"} for name in Application().config.jobs}) as app:
        doc = (await app.call("build_skill")).answer
        assert "My_App JOB" not in doc
        assert "My_App start" not in doc
        assert "http://" not in doc
        assert "MCP" not in doc


async def test_language_and_version_specific_templates():
    templates = {
        "$version": {"en": "Fallback release $version"},
        "1.0.0": {"en": "Use $app $version", "zh": "使用 $app $version"},
    }
    async with Example(skill={"language": "zh", "templates": templates}) as app:
        reply = await app.call("build_skill")
        assert reply.metadata["version"] == app.spec.version
        assert "使用 My_App 1.0.0" in reply.answer
        english = (await app.call("build_skill", language="en")).answer
        assert "Use My_App 1.0.0" in english
        assert "Fallback release" not in english
        assert not (await app.call("build_skill", language="fr")).success


async def test_build_skill_uses_caller_scope_and_action_schemas():
    scope = Caller("reader", {"build_skill": {}, "manage_jobs": {"actions": ["get"]}})
    async with Application(
        scope=scope, presets=["operations"], jobs={"manage_jobs": {"exposure": "http"}}
    ) as app:
        doc = (await app.call("build_skill")).answer
        assert "action=get" in doc
        assert "action=pause" not in doc
        assert "health_check" not in doc
        assert "manage_components" not in doc


async def test_build_skill_remote_respects_publication(monkeypatch):
    monkeypatch.delenv("FLOWLLM_TOKEN", raising=False)
    async with (
        Application(
            service={"mcp": {"enabled": False}},
            access={"roles": {"public": {"jobs": {"help": {}, "build_skill": {}}}}},
        ) as app,
        AsyncClient(transport=ASGITransport(app=HttpService(app).api), base_url="http://test") as c,
    ):
        response = await c.post("/jobs/build_skill")
        doc = response.json()["answer"]
        assert "### `flowllm help`" in doc
        assert "### `flowllm build_skill`" in doc
        assert "http://127.0.0.1" not in doc
        assert "MCP" not in doc
        assert "health_check" not in doc
        assert (await c.post("/jobs/build_skill", json={"output": "/tmp"})).status_code == 422


async def test_local_skill_respects_config_and_disabled_job(tmp_path):
    path = tmp_path / "config.yaml"
    path.write_text("skill:\n  language: zh\n")
    args = ["run", "build_skill", "--config", str(path)]
    result = await cli(Example, args)
    assert isinstance(result, dict)
    assert "## CLI 快速开始" in result["answer"]
    path.write_text("jobs: {build_skill: {enabled: false}}")
    disabled = await cli(Example, args)
    assert isinstance(disabled, dict)
    assert disabled["metadata"]["error"]["code"] == "not_found"


async def test_example_round_trip_and_hidden_fields():
    example = {"name": "123", "limit": 3, "filters": ["A B", "O'Hare"], "live": False}
    skill = {"examples": {"lookup": example}, "description": "Query the catalog."}
    fields = {
        "name": {"type": "string"},
        "limit": {"type": "integer", "default": 20},
        "filters": {"type": "array", "items": {"type": "string"}},
        "live": {"type": "boolean", "default": False},
        "token": {"type": "string", "default": "secret-default"},
        "pin": {"type": "string", "writeOnly": True, "default": "private-pin"},
    }
    jobs = {
        "lookup": {
            "exposure": "tool",
            "steps": [{"backend": "version_step"}],
            "parameters": {"properties": fields, "required": ["name"]},
        }
    }
    jobs.update({n: {"exposure": "internal"} for n in Application().config.jobs})
    service = {"mcp": {"prefix": "test_"}}
    async with Example(jobs=jobs, skill=skill, service=service) as app:
        result = await app.call("build_skill")
        assert result.success
        assert result.metadata["jobs"] == 1
        assert "My_App build_skill" not in result.answer
        guide, mcp = result.answer.split("## MCP access")
        cmd = guide.split("### `", 1)[1].split("`", 1)[0]
        assert parse(shlex.split(cmd)[2:]) == example
        assert f"`{json.dumps(example)}`" in mcp
        assert "`lookup` → `test_lookup`" in mcp
        assert "Query the catalog." in guide
        assert "| `live` | boolean | No | `false` |" in guide
        assert "secret-default" not in result.answer
        assert "private-pin" not in result.answer
        assert "My_App help" not in result.answer

    for invalid in ({"limit": "bad"}, {"name": "one", "pin": "private-pin"}):
        async with Example(jobs=jobs, skill={"examples": {"lookup": invalid}}) as app:
            result = await app.call("build_skill")
            assert not result.success
            assert "private-pin" not in str(result.metadata)


@pytest.mark.parametrize(
    ("example", "allowed"),
    [
        ({"accounts": [{"name": "Flow"}]}, True),
        ({"accounts": [{"api_key": "private-value"}]}, False),
        ({"accounts": [{"pin": "private-value"}]}, False),
    ],
)
async def test_skill_checks_nested_examples(example, allowed):
    schema = {
        "$defs": {
            "account": {"type": "object", "properties": {"pin": {"type": "string", "writeOnly": True}}}
        },
        "properties": {"accounts": {"type": "array", "items": {"$ref": "#/$defs/account"}}},
    }
    lookup = {"exposure": "tool", "steps": [{"backend": "version_step"}], "parameters": schema}
    async with Example(jobs={"lookup": lookup}, skill={"examples": {"lookup": example}}) as app:
        result = await app.call("build_skill")
        assert result.success is allowed
        assert "private-value" not in result.model_dump_json()
        if allowed:
            assert json.dumps(example) in result.answer
        else:
            assert result.metadata["error"]["code"] == "invalid_example"


@pytest.mark.parametrize("language", ["en", "zh"])
async def test_mcp_caller_only_sees_authorized_tools(monkeypatch, language):
    monkeypatch.setenv("FLOWLLM_TOKEN", "private-token")
    monkeypatch.setenv("FLOWLLM_URL", "https://private.example")
    scope = Caller("reader", {"build_skill": {}, "help": {}, "version": {}}, protocol="mcp")
    async with Example(
        scope=scope,
        service={"mcp": {"prefix": "x_"}},
        jobs={"help": {"exposure": "http"}},
        skill={"description": "local-only", "templates": {"$version": {"en": "local-only"}}},
    ) as app:
        result = await app.call("build_skill", language=language)
        assert result.metadata["jobs"] == 2
        assert "x_version" in result.answer
        assert "My_App help" not in result.answer
        assert "local-only" not in result.answer
        assert "http://" not in result.answer
        assert "FLOWLLM_URL" in result.answer
        assert "FLOWLLM_TOKEN" in result.answer
        assert "Bearer" in result.answer
        assert "private-token" not in result.answer
        assert "private.example" not in result.answer
