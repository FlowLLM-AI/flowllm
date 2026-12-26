"""Regression tests for component binding, request isolation and job scheduling."""

import asyncio
import sys

import pytest

from flowllm import Application, AppSpec, BaseComponent, BaseStep, FlowError, Ref, Request, Settings, register
from flowllm.components.daemon_client import DaemonClient
from flowllm.core import Caller
from flowllm.services.cli import cli

__all__ = ["Collect", "Source", "Submit"]


@register("demo")
class Source(BaseComponent):
    component_type = "source"

    async def _start(self):
        if self.name == "offline":
            raise RuntimeError("offline")


class Input(Request):
    job_name: str


class CollectSettings(Settings):
    tags: list[str]


@register("collect")
class Collect(BaseStep):
    input_model = Input
    source = Ref(Source)
    settings_model = CollectSettings

    async def execute(self, ctx):
        assert self.source.is_started
        assert self.source is ctx.app.graph.items["source", "local"]
        self.settings.tags.append(ctx.request.job_name)
        await asyncio.sleep(0)
        ctx.response.answer = self.settings.tags


@register("submit")
class Submit(BaseStep):
    daemon_client = Ref(DaemonClient)


class Example(Application):
    spec = AppSpec("sample", "1")
    modules = (sys.modules[__name__],)


COLLECT = {"backend": "collect", "refs": {"source": "local"}, "settings": {"tags": []}}


async def test_multiple_steps_keep_the_request_and_isolate_settings():
    job = {"steps": [{"backend": "version_step"}, COLLECT]}
    async with Example(components={"source": {"local": {"backend": "demo"}}}, jobs={"sample": job}) as app:
        replies = await asyncio.gather(*(app.call("sample", job_name=n) for n in ("a", "b")))
        assert [r.answer for r in replies] == [["a"], ["b"]]
        assert app.config.jobs["sample"].steps[1].settings["tags"] == []
        assert app.job_manager.jobs["sample"].schema(app.scope)["required"] == ["job_name"]
    with pytest.raises(FlowError, match="inconsistent step input models"):
        Example(
            components={"source": {"local": {"backend": "demo"}}},
            jobs={"sample": {"steps": [COLLECT, {"backend": "help_step"}]}},
        )


async def test_local_commands_bind_only_the_required_components(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    import yaml

    path = tmp_path / "app.yaml"
    path.write_text(
        yaml.safe_dump(
            {
                "presets": ["operations"],
                "components": {"source": {"local": {"backend": "demo"}, "offline": {"backend": "demo"}}},
                "jobs": {"collect": {"steps": [COLLECT]}, "manage_components": {"expose": True}},
            }
        )
    )
    with pytest.raises(ValueError, match="DaemonClient"):
        Example(jobs={"submit": {"steps": [{"backend": "submit", "refs": {"daemon_client": "default"}}]}})

    async def run(job, *params):
        reply = await cli(Example, ["run", job, "--config", str(path), *params])
        assert isinstance(reply, dict)
        return reply

    assert (await run("version"))["answer"] == "1"
    assert (await run("collect", "job_name=input"))["answer"] == ["input"]
    manage = ["manage_components", "kind=source"]
    components = await run(*manage, "action=list")
    assert {item["name"] for item in components["answer"]} == {"local", "offline"}
    assert not any(item["started"] for item in components["answer"])
    assert (await run(*manage, "action=health", "name=local"))["answer"]["status"] == "healthy"
    assert (await run(*manage, "action=health", "name=offline"))["answer"]["status"] == "unavailable"
    result = await run("build_skill")
    assert result["success"]
    text = result["answer"]
    assert "sample submit" not in text
    assert "manage_service" not in text


async def test_event_and_machine_results_are_snapshots():
    async with Application(presets=["operations"]) as app:

        async def modify(event):
            event.origin["execution_id"] = "edited"

        app.events.subscribe("job.started", modify)
        first = await app.call("machine_status", sections=["memory"])
        first.answer["sections"]["memory"]["data"]["used_bytes"] = -1
        second = await app.call("machine_status", sections=["memory"])
        assert second.answer["sections"]["memory"]["data"]["used_bytes"] >= 0
        assert (
            first.metadata["execution_id"]
            == app.job_manager.history.finished["machine_status"][1]["execution_id"]
        )


def test_invalid_machine_section_is_rejected():
    with pytest.raises(ValueError, match=r"machine_status\.sections"):
        Application(access={"roles": {"reader": {"jobs": {"machine_status": {"sections": ["memroy"]}}}}})


async def test_calendar_and_scheduler_scope():
    steps = [{"backend": "version_step"}]
    with pytest.raises(ValueError, match="choose cron"):
        Application(schedules={"bad": {"job": "version"}})
    with pytest.raises(ValueError, match=r"schedules\.bad"):
        Application(schedules={"bad": {"job": "version", "cron": "0 0 31 2 *"}})
    jobs = {n: {"steps": steps} for n in ("old", "blocked")}
    schedules = {
        "old": {"job": "old", "cron": "0 0 1 1 * 0 2020"},
        "blocked": {"job": "blocked", "interval": 1},
    }
    scope = Caller("embedded", {"old": {}, "manage_jobs": {}})
    async with Application(
        scope=scope, presets=["operations"], scheduler=True, jobs=jobs, schedules=schedules
    ) as app:
        await asyncio.sleep(0)
        assert app.schedules.timers["blocked"].loop is None
        assert app.job_manager.history.stats("old")["total"] == 0
        assert (await app.call("manage_jobs", action="get", name="old")).answer["state"] == "completed"
        denied = await app.call(
            "manage_jobs",
            action="restart",
            name="blocked",
            expected_worker_id=app.worker_id,
            request_key="test",
        )
        assert denied.metadata["error"]["code"] == "forbidden"


async def test_scheduler_failure_is_visible(monkeypatch):
    from flowllm.core.schedules.timer import Timer

    def fail(self, now):
        raise RuntimeError("private detail")

    monkeypatch.setattr(Timer, "following", fail)
    jobs = {"timer": {"steps": [{"backend": "version_step"}]}}
    schedules = {"timer": {"job": "timer", "cron": "0 9 * * *"}}
    async with Application(scheduler=True, schedules=schedules, presets=["operations"], jobs=jobs) as app:
        loop = app.schedules.timers["timer"].loop
        assert loop is not None
        await loop
        status = (await app.call("manage_jobs", action="get", name="timer")).answer
        assert status["state"] == "failed"
        assert status["schedules"][0]["error"] == "RuntimeError"


async def test_concurrent_restarts_share_a_request_key():
    jobs = {name: {"steps": [{"backend": "version_step"}]} for name in ("a", "b")}
    async with Application(
        scheduler=True,
        presets=["operations"],
        jobs=jobs,
        schedules={n: {"job": n, "interval": 1} for n in jobs},
    ) as app:
        await asyncio.sleep(0)
        args = {"action": "restart", "expected_worker_id": app.worker_id, "request_key": "same"}
        results = await asyncio.gather(*(app.call("manage_jobs", name=n, **args) for n in jobs))
        assert sum(r.success for r in results) == 1
        assert next(r for r in results if not r.success).metadata["error"]["code"] == "request_conflict"
        name = next(r for r in results if r.success).answer["name"]
        loop = app.schedules.timers[name].loop
        assert (await app.call("manage_jobs", name=name, **args)).success
        assert app.schedules.timers[name].loop is loop


async def test_failed_lazy_dependency_does_not_affect_other_jobs():
    async with Example(
        lazy_components=True,
        components={"source": {"local": {"backend": "demo"}, "offline": {"backend": "demo"}}},
        jobs={
            "bad": {"steps": [{**COLLECT, "refs": {"source": "offline"}}]},
            "good": {"steps": [COLLECT]},
        },
    ) as app:
        assert not (await app.call("bad", job_name="fail")).success
        assert (await app.call("good", job_name="ok")).answer == ["ok"]
        assert (await app.call("version")).success


async def test_yaml_parameters_validate_nested_input_and_local_references():
    schema = {
        "$defs": {"item": {"type": "object", "required": ["name"]}},
        "properties": {"items": {"type": "array", "items": {"$ref": "#/$defs/item"}}},
        "required": ["items"],
    }
    job = {"steps": [{"backend": "version_step"}], "parameters": schema}
    async with Example(jobs={"lookup": job}) as app:
        assert (await app.call("lookup", items=[{"name": "Flow"}])).success
        for params in ({}, {"items": [{}]}, {"items": [], "other": "value"}):
            assert (await app.call("lookup", **params)).metadata["error"]["code"] == "invalid_request"
    with pytest.raises(FlowError, match=r"jobs\.lookup\.parameters"):
        Example(jobs={"lookup": {**job, "parameters": {"type": "bad"}}})
