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
