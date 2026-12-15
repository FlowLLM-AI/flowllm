import asyncio

import pytest
from httpx import ASGITransport, AsyncClient
from jsonschema import Draft202012Validator

from flowllm import Application, AppSpec, BaseStep, FlowError
from flowllm.core import Caller
from flowllm.schema import ManageJobsRequest, ManageTaskRequest
from flowllm.services import HttpService


class ActionStep(BaseStep):
    async def execute(self):
        ctx = self.context
        ctx.app.calls.append(ctx.arguments.get("action"))
        if ctx.queue is not None:
            await ctx.emit("started")
        if ctx.arguments.get("action") == "wait":
            ctx.app.entered.set()
            await asyncio.Event().wait()
        ctx.response.answer = "ok"


def register(registry):
    registry.register("step", "action", ActionStep)


class TestApp(Application):
    __test__ = False
    spec = AppSpec("test", "1", register=register)

    def __init__(self, **config):
        self.calls = []
        self.entered = asyncio.Event()
        jobs = {
            name: {
                "backend": backend,
                "enable_serve": True,
                "steps": [{"backend": "action"}],
                "parameters": {"properties": {"action": {"type": "string"}}},
            }
            for name, backend in (("query", "base"), ("feed", "stream"))
        }
        super().__init__(jobs=jobs, service={"mcp": {"enabled": False}}, **config)


async def test_action_restrictions_before_http_and_stream_execution(monkeypatch):
    monkeypatch.delenv("FLOWLLM_TOKEN", raising=False)
    scope = Caller("reader", {name: {"actions": ["read"]} for name in ("query", "feed")})
    async with (
        TestApp(scope=scope) as app,
        AsyncClient(transport=ASGITransport(app=HttpService(app).api), base_url="http://local") as c,
    ):
        for name in ("query", "feed"):
            for body in ({}, {"action": ""}, {"action": "write"}):
                assert (await c.post("/" + name, json=body)).status_code == 403
        assert (await app.call("query", action="write")).metadata["error"]["code"] == "forbidden"
        chunks = [chunk async for chunk in app.stream("feed", action="write")]
        assert chunks[0].data["code"] == "forbidden"
        assert app.calls == []
        assert (await c.post("/query", json={"action": "read"})).json()["answer"] == "ok"
        sse = await c.post("/feed", json={"action": "read"})
        assert "started" in sse.text
        assert sse.text.endswith("data: [DONE]\n\n")
        assert app.calls == ["read", "read"]


async def test_close_cancels_active_requests_and_streams():
    app = TestApp()
    async with app:
        request = asyncio.create_task(app.call("query", action="wait"))
        await asyncio.wait_for(app.entered.wait(), 1)
        stream = app.stream("feed", action="wait")
        assert (await anext(stream)).data == "started"
    with pytest.raises(asyncio.CancelledError):
        await request
    assert (await anext(stream)).data["cancelled"]
    await stream.aclose()
    assert not app.job_manager.handles
    assert not app.job_manager.history.active
    with pytest.raises(FlowError, match="not_started"):
        app.stream("feed")


def test_action_schemas_accept_optional_null_fields():
    for model, action in ((ManageJobsRequest, "running"), (ManageTaskRequest, "list")):
        schema = model.schema()
        params = {"action": action, "name": None}
        model.validate(params)
        Draft202012Validator(schema).validate(params)


async def test_unmanaged_app_filters_daemon_jobs_without_widening_allowlists():
    async with Application(
        service={"jobs": ["manage_service", "manage_task"], "mcp": {"jobs": ["manage_task"]}},
        jobs={"manage_service": {"enable_serve": True}, "manage_task": {"enable_serve": True}},
    ) as app:
        assert not app.job_manager.public(Caller(protocol="http"))
        assert not app.job_manager.public(Caller(protocol="mcp"))
        assert (await app.call("version")).success
    with pytest.raises(ValueError, match="unknown service job"):
        Application(service={"jobs": ["misspelled"]})


async def test_events_preserve_each_publishers_scope():
    from flowllm.core import EventBus
    from flowllm.core.scope import current_caller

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


def test_discovery_respects_scopes_and_management_names():
    app = TestApp()
    query = app.job_manager.jobs["query"]
    assert query.schema(Caller("reader", {"query": {"actions": ["read"]}}))["properties"]["action"][
        "enum"
    ] == ["read"]
    assert "enum" not in query.schema(Caller())["properties"]["action"]
    assert not app.job_manager.public(Caller("none", {"query": {"actions": []}}))
    with pytest.raises(ValueError, match="requires job manage_jobs"):
        Application(jobs={"alias": {"enable_serve": True, "steps": [{"backend": "manage_jobs_step"}]}})


async def test_scheduler_restart_reinitializes_and_reports_disabled():
    steps = [{"backend": "version_step"}]
    jobs = {
        "cron": {"backend": "cron", "cron": "0 0 1 1 *", "init_steps": steps, "cron_steps": steps},
        "disabled": {"backend": "background", "enabled": False, "steps": steps},
    }
    app = Application(presets=["operations"], scheduler=True, jobs=jobs)
    for count in (1, 2):
        async with app:
            await asyncio.sleep(0)
            assert app.job_manager.history.stats("cron")["succeeded"] == count
            job = (await app.call("manage_jobs", action="get", name="disabled")).answer
            assert job["state"] == "disabled"
            await app.call("manage_jobs", action="pause", name="cron", expected_worker_id=app.worker_id)
            assert app.job_manager.jobs["cron"].next_run is None
            await app.call("manage_jobs", action="resume", name="cron", expected_worker_id=app.worker_id)


class WaitForCancel(BaseStep):
    async def execute(self):
        ctx = self.context
        ctx.app.runs.put_nowait(ctx.execution)
        await asyncio.Event().wait()


class SchedulerApp(Application):
    spec = AppSpec("watcher", "1", register=lambda reg: reg.register("step", "wait", WaitForCancel))

    def __init__(self):
        self.runs = asyncio.Queue()
        wait = [{"backend": "wait"}]
        super().__init__(
            presets=["operations"],
            scheduler=True,
            jobs={
                "watch": {"backend": "background", "steps": wait, "interval": 0.01},
                "daily": {"backend": "cron", "cron": "0 0 1 1 *", "cron_steps": wait, "cancellable": True},
            },
        )


async def test_cancel_only_stops_one_scheduled_execution():
    async with SchedulerApp() as app:
        first = await asyncio.wait_for(app.runs.get(), 1)
        cancelled = await app.call(
            "manage_jobs",
            action="cancel",
            name="watch",
            execution_id=first["execution_id"],
            expected_worker_id=app.worker_id,
        )
        assert cancelled.success
        second = await asyncio.wait_for(app.runs.get(), 1)
        assert first["state"] == "cancelled"
        assert second["job"] == "watch"
        assert second["request_id"] != first["request_id"]
        daily = app.job_manager.jobs["daily"]
        run = asyncio.create_task(app.job_manager.scheduled(daily, "scheduled"))
        record = await asyncio.wait_for(app.runs.get(), 1)
        assert (
            await app.call(
                "manage_jobs",
                action="cancel",
                name="daily",
                execution_id=record["execution_id"],
                expected_worker_id=app.worker_id,
            )
        ).success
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
    async with TestApp(presets=["operations"]) as app:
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
        TestApp(presets=["operations"]) as app,
        AsyncClient(transport=ASGITransport(app=HttpService(app).api), base_url="http://local") as client,
    ):
        app.job_manager.jobs["query"].config.cancellable = True
        request = asyncio.create_task(client.post("/" + name, json={"action": "wait"}))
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
