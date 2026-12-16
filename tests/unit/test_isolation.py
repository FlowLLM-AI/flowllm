"""Regression tests for component binding, request isolation and job scheduling."""

import asyncio

import pytest

from flowllm import Application, AppSpec, BaseComponent, BaseStep, FlowError, Ref, Request
from flowllm.components import DaemonClient
from flowllm.core import Caller
from flowllm.services.cli import cli


class Source(BaseComponent):
    component_type = "source"

    async def _start(self):
        if self.name == "offline":
            raise RuntimeError("offline")


class Input(Request):
    job_name: str


class Collect(BaseStep):
    input_model = Input
    source = Ref(Source)
    settings: dict[str, list[str]]

    async def execute(self):
        ctx = self.context
        assert self.source.is_started
        assert self.source is ctx.app.graph.items["source", "local"]
        self.settings["tags"].append(ctx.request.job_name)
        await asyncio.sleep(0)
        ctx.response.answer = self.settings["tags"]


class Submit(BaseStep):
    daemon_client = Ref(DaemonClient)


def register(registry):
    registry.register("source", "demo", Source)
    registry.register("step", "collect", Collect)
    registry.register("step", "submit", Submit)


class Example(Application):
    spec = AppSpec("sample", "1", register=register)


COLLECT = {"backend": "collect", "source": "local", "settings": {"tags": []}}


async def test_multiple_steps_keep_the_request_and_isolate_settings():
    job = {"steps": [{"backend": "version_step"}, COLLECT]}
    async with Example(components={"source": {"local": {"backend": "demo"}}}, jobs={"sample": job}) as app:
        assert (await app.call(job_name="version")).success
        replies = await asyncio.gather(*(app.call("sample", job_name=n) for n in ("a", "b")))
        assert [r.answer for r in replies] == [["a"], ["b"]]
        assert app.config.jobs["sample"].steps[1]["settings"]["tags"] == []
        assert app.job_manager.jobs["sample"].schema(app.scope)["required"] == ["job_name"]
    with pytest.raises(FlowError, match="inconsistent step input models"):
        Example(jobs={"sample": {"steps": [COLLECT, {"backend": "help_step"}]}})


async def test_local_commands_bind_only_the_required_components(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    args = [
        "components.source.offline.backend=demo",
        "components.source.local.backend=demo",
        'jobs.submit.steps=[{"backend":"submit","daemon_client":"default"}]',
        "jobs.submit.enable_serve=true",
        'jobs.collect.steps=[{"backend":"collect","source":"local","settings":{"tags":[]}}]',
    ]
    assert (await cli(Example, ["start", "job=version", *args]))["answer"] == "1"
    assert (await cli(Example, ["start", "job=collect", "job_name=input", *args]))["answer"] == ["input"]
    reply = await cli(Example, ["start", "job=submit", *args])
    assert reply["metadata"]["error"]["code"] == "daemon_unavailable"
    components = await cli(
        Example,
        ["start", "job=manage_components", 'presets=["operations"]', "action=list", "kind=source", *args],
    )
    assert {item["name"] for item in components["answer"]} == {"local", "offline"}
    assert not any(item["started"] for item in components["answer"])
    health = ["start", "job=manage_components", 'presets=["operations"]', "action=health", "kind=source"]
    assert (await cli(Example, [*health, "name=local", *args]))["answer"]["status"] == "healthy"
    assert (await cli(Example, [*health, "name=offline", *args]))["answer"]["status"] == "unavailable"
    result = await cli(Example, ["build", "skill", *args])
    assert result["success"]
    text = (tmp_path / result["answer"]).read_text()
    assert "sample submit" in text
    assert "Requires a running managed service" in text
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


def test_restricted_machine_schema_and_invalid_sections():
    app = Application(presets=["operations"])
    job = app.job_manager.jobs["machine_status"]
    caller = Caller("host", {"machine_status": {"sections": ["memory"]}})
    schema = job.schema(caller)["properties"]["sections"]
    assert schema["anyOf"][0]["items"]["enum"] == ["memory"]
    with pytest.raises(ValueError, match=r"machine_status\.sections"):
        Application(access={"roles": {"reader": {"jobs": {"machine_status": {"sections": ["memroy"]}}}}})


async def test_calendar_and_scheduler_scope():
    steps = [{"backend": "version_step"}]
    cron = {"backend": "cron", "cron_steps": steps}
    with pytest.raises(ValueError, match=r"jobs\.bad\.cron"):
        Application(jobs={"bad": {**cron, "cron": "0 0 31 2 *"}})
    jobs = {
        "old": {**cron, "cron": "0 0 1 1 * 0 2020", "init_steps": steps},
        "blocked": {"backend": "background", "steps": steps},
    }
    scope = Caller("embedded", {"old": {}, "manage_jobs": {}})
    async with Application(scope=scope, presets=["operations"], scheduler=True, jobs=jobs) as app:
        await asyncio.sleep(0)
        assert app.job_manager.jobs["blocked"].loop is None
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
    from flowllm.jobs import CronJob

    async def fail(self):
        raise RuntimeError("private detail")

    monkeypatch.setattr(CronJob, "supervise", fail)
    jobs = {"timer": {"backend": "cron", "cron": "0 9 * * *", "cron_steps": [{"backend": "version_step"}]}}
    async with Application(scheduler=True, presets=["operations"], jobs=jobs) as app:
        await asyncio.gather(app.job_manager.jobs["timer"].loop, return_exceptions=True)
        status = (await app.call("manage_jobs", action="get", name="timer")).answer
        assert status["state"] == "failed"
        assert status["schedule"]["error"] == "RuntimeError"


async def test_concurrent_restarts_share_a_request_key():
    jobs = {name: {"backend": "background", "steps": [{"backend": "version_step"}]} for name in ("a", "b")}
    async with Application(scheduler=True, presets=["operations"], jobs=jobs) as app:
        await asyncio.sleep(0)
        args = {"action": "restart", "expected_worker_id": app.worker_id, "request_key": "same"}
        results = await asyncio.gather(*(app.call("manage_jobs", name=n, **args) for n in jobs))
        assert sum(r.success for r in results) == 1
        assert next(r for r in results if not r.success).metadata["error"]["code"] == "request_conflict"
        name = next(r for r in results if r.success).answer["name"]
        loop = app.job_manager.jobs[name].loop
        assert (await app.call("manage_jobs", name=name, **args)).success
        assert app.job_manager.jobs[name].loop is loop


async def test_failed_lazy_dependency_does_not_affect_other_jobs():
    async with Example(
        lazy_components=True,
        components={"source": {"local": {"backend": "demo"}, "offline": {"backend": "demo"}}},
        jobs={
            "bad": {"steps": [{**COLLECT, "source": "offline"}]},
            "good": {"steps": [COLLECT]},
        },
    ) as app:
        assert not (await app.call("bad", job_name="fail")).success
        assert (await app.call("good", job_name="ok")).answer == ["ok"]
        assert (await app.call(job_name="version")).success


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
