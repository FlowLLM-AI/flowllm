import asyncio
import sys

import pytest
from httpx import ASGITransport, AsyncClient
from jsonschema import validate

from flowllm import Application, AppSpec, BaseStep, FlowError, register
from flowllm.core import Caller
from flowllm.schema import ManageJobsRequest, ManageTaskRequest
from flowllm.services import HttpService

__all__ = ["ActionStep", "WaitForCancel"]


@register("action")
class ActionStep(BaseStep):
    async def execute(self, ctx):
        ctx.app.calls.append(ctx.arguments.get("action"))
        if ctx.queue is not None:
            await ctx.emit("started")
        if ctx.arguments.get("action") == "wait":
            ctx.app.entered.set()
            await asyncio.Event().wait()
        ctx.response.answer = "ok"


class ActionApp(Application):
    spec = AppSpec("test", "1")
    modules = (sys.modules[__name__],)

    def __init__(self, **config):
        self.calls = []
        self.entered = asyncio.Event()
        jobs = {
            name: {
                "mode": backend,
                "exposure": "http",
                "cancellable": backend == "json",
                "steps": [{"backend": "action"}],
                "parameters": {"properties": {"action": {"type": "string"}}},
            }
            for name, backend in (("query", "json"), ("feed", "stream"))
        }
        super().__init__(
            jobs=jobs,
            access={"roles": {"public": {"jobs": {"feed": {}, "query": {}}}}},
            service={"mcp": {"enabled": False}},
            **config,
        )


async def test_action_restrictions_before_http_and_stream_execution(monkeypatch):
    monkeypatch.delenv("FLOWLLM_TOKEN", raising=False)
    scope = Caller("reader", {name: {"actions": ["read"]} for name in ("query", "feed")})
    async with (
        ActionApp(scope=scope) as app,
        AsyncClient(transport=ASGITransport(app=HttpService(app).api), base_url="http://local") as c,
    ):
        query = app.job_manager.jobs["query"]
        assert query.schema(scope)["properties"]["action"]["enum"] == ["read"]
        assert "enum" not in query.schema(Caller())["properties"]["action"]
        assert not app.job_manager.public(Caller("none", {"query": {"actions": []}}))
        for name in ("query", "feed"):
            for body in ({}, {"action": "write"}):
                assert (await c.post("/jobs/" + name, json=body)).status_code == 403
        assert (await app.call("query", action="write")).metadata["error"]["code"] == "forbidden"
        chunks = [chunk async for chunk in app.stream("feed", action="write")]
        assert chunks[0].data["code"] == "forbidden"
        assert app.calls == []
        assert (await c.post("/jobs/query", json={"action": "read"})).json()["answer"] == "ok"
        sse = await c.post("/jobs/feed", json={"action": "read"})
        assert "started" in sse.text
        assert sse.text.endswith("data: [DONE]\n\n")
        assert app.calls == ["read", "read"]


async def test_close_cancels_active_requests_and_streams():
    app = ActionApp()
    async with app:
        request = asyncio.create_task(app.call("query", action="wait"))
        await asyncio.wait_for(app.entered.wait(), 1)
        stream = app.stream("feed", action="wait")
        assert (await anext(stream)).data == "started"
    with pytest.raises(asyncio.CancelledError):
        await request
    error, done = [chunk async for chunk in stream]
    assert error.event == "error"
    assert error.data["code"] == "cancelled"
    assert done.event == "done"
    assert done.data["cancelled"]
    assert not app.job_manager.handles
    assert not app.job_manager.history.active
    with pytest.raises(FlowError, match="not_started"):
        app.stream("feed")


def test_action_schemas_accept_optional_null_fields():
    for model, action in ((ManageJobsRequest, "running"), (ManageTaskRequest, "list")):
        schema = model.schema()
        params = {"action": action, "name": None}
        model.validate(params)
        validate(params, schema)


def test_unmanaged_app_rejects_inapplicable_config():
    with pytest.raises(ValueError, match="manage_service"):
        Application(jobs={"manage_service": {"exposure": "http"}})
    with pytest.raises(ValueError, match=r"service\.jobs"):
        Application(service={"jobs": ["version"]})


async def test_events_preserve_each_publishers_scope():
    from flowllm.core import EventBus
    from flowllm.core.access.policy import current_caller

    bus = EventBus("demo")
    observed = []

    async def listener(event):
        observed.append(current_caller.get())
        if event.attributes["cancel"]:
            raise asyncio.CancelledError

    bus.subscribe("probe", listener)
    callers = [Caller("owner"), Caller("reader", {"help": {}})]
    for caller in callers:
        token = current_caller.set(caller)
        try:
            bus.publish("probe", cancel=caller is callers[0])
        finally:
            current_caller.reset(token)
    await bus.close()
    assert observed == callers
    assert bus.failed == 1


async def test_scheduler_restart_reinitializes_and_reports_disabled():
    steps = [{"backend": "version_step"}]
    jobs = {
        "cron": {"steps": steps},
        "disabled": {"steps": steps, "enabled": False},
    }
    app = Application(
        presets=["operations"],
        scheduler=True,
        jobs=jobs,
        schedules={
            "timer": {"job": "cron", "cron": "0 0 1 1 *", "init_job": "version"},
            "inactive": {"job": "cron", "interval": 5, "enabled": False},
        },
    )
    for count in (1, 2):
        async with app:
            await asyncio.sleep(0.01)
            assert app.job_manager.history.stats("version")["succeeded"] == count
            assert (await app.call("cron")).success
            job = (await app.call("manage_jobs", action="get", name="disabled")).answer
            assert job["state"] == "disabled"
            target = {"name": "cron", "expected_worker_id": app.worker_id}
            assert (await app.call("manage_jobs", action="pause", **target)).answer["state"] == "paused"
            assert app.schedules.timers["timer"].next_run is None
            assert (await app.call("manage_jobs", action="resume", **target)).answer["state"] == "active"


@register("wait")
class WaitForCancel(BaseStep):
    async def execute(self, ctx):
        ctx.app.runs.put_nowait(ctx.execution)
        await asyncio.Event().wait()


class SchedulerApp(Application):
    spec = AppSpec("watcher", "1")
    modules = (sys.modules[__name__],)

    def __init__(self):
        self.runs = asyncio.Queue()
        wait = [{"backend": "wait"}]
        super().__init__(
            presets=["operations"],
            scheduler=True,
            jobs={
                "watch": {"steps": wait},
                "daily": {"steps": wait, "cancellable": True},
            },
            schedules={
                "watch": {"job": "watch", "interval": 0.01},
                "daily": {"job": "daily", "cron": "0 0 1 1 *"},
            },
        )


async def test_cancel_only_stops_one_scheduled_execution():
    async with SchedulerApp() as app:

        async def cancel(record):
            reply = await app.call(
                "manage_jobs",
                action="cancel",
                name=record["job"],
                execution_id=record["execution_id"],
                expected_worker_id=app.worker_id,
            )
            assert reply.success

        first = await asyncio.wait_for(app.runs.get(), 1)
        await cancel(first)
        second = await asyncio.wait_for(app.runs.get(), 1)
        assert first["state"] == "cancelled"
        assert second["job"] == "watch"
        assert second["request_id"] != first["request_id"]
        daily = app.job_manager.jobs["daily"]
        run = asyncio.create_task(app.job_manager.execute(daily, {}, Caller("scheduler"), "scheduled"))
        record = await asyncio.wait_for(app.runs.get(), 1)
        assert record["job"] == "daily"
        await cancel(record)
        result = await asyncio.wait_for(run, 1)
        assert result.metadata["execution_id"] == record["execution_id"]
        assert result.metadata["error"]["code"] == "cancelled"
        assert record["state"] == "cancelled"
    assert not app.job_manager.handles


async def test_restarted_loop_does_not_inherit_management_request():
    async with SchedulerApp() as app:
        original = await asyncio.wait_for(app.runs.get(), 1)
        target = {"name": "watch", "expected_worker_id": app.worker_id}
        # Cancel and restart in the same event-loop turn. The old supervisor must exit.
        cancel, restart = await asyncio.wait_for(
            asyncio.gather(
                app.call("manage_jobs", action="cancel", execution_id=original["execution_id"], **target),
                app.call("manage_jobs", action="restart", request_key="r1", **target),
            ),
            1,
        )
        assert cancel.success
        assert restart.success
        first = await asyncio.wait_for(app.runs.get(), 1)
        assert first["request_id"] != restart.metadata["request_id"]
        assert "parent_execution_id" not in first


async def test_sdk_discovery_and_history_are_snapshots():
    async with ActionApp(presets=["operations"]) as app:
        help_result = await app.call("help", name="query")
        help_result.answer[0]["parameters"]["properties"]["action"]["type"] = "integer"
        assert (await app.call("query", action="read")).success

        async def inspect(action):
            return (await app.call("manage_jobs", action=action, name="query")).answer

        (await inspect("get"))["last_execution"]["state"] = "edited"
        (await inspect("history"))["items"][0]["task_ids"].append("new")
        latest = (await inspect("history"))["items"][0]
        assert latest["state"] == "succeeded"
        assert latest["task_ids"] == []


@pytest.mark.parametrize("name", ["query", "feed"])
async def test_http_cancel_reports_failure_to_waiting_client(name, monkeypatch):
    monkeypatch.delenv("FLOWLLM_TOKEN", raising=False)
    async with (
        ActionApp(presets=["operations"]) as app,
        AsyncClient(transport=ASGITransport(app=HttpService(app).api), base_url="http://local") as client,
    ):
        request = asyncio.create_task(client.post("/jobs/" + name, json={"action": "wait"}))
        await asyncio.wait_for(app.entered.wait(), 1)
        eid = next(iter(app.job_manager.handles))
        result = await app.call(
            "manage_jobs", action="cancel", name=name, execution_id=eid, expected_worker_id=app.worker_id
        )
        assert result.success
        response = await asyncio.wait_for(request, 1)
        if name == "query":
            assert response.is_error
            assert response.json()["metadata"]["error"]["code"] == "cancelled"
            assert response.json()["metadata"]["execution_id"] == eid
        else:
            assert '"event":"error"' in response.text
            assert '"code":"cancelled"' in response.text
            assert response.text.endswith("data: [DONE]\n\n")
        assert not app.job_manager.handles
