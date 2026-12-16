import asyncio
import logging
import sys

import pytest
from httpx import ASGITransport, AsyncClient

from flowllm import Application, AppSpec, BaseComponent, BaseStep, FlowError, Ref, Request, register
from flowllm.services import HttpService

__all__ = ["Echo", "Node"]


@register("node")
class Node(BaseComponent):
    component_type = "node"

    def __init__(self, *, parent=None, **settings):
        super().__init__(**settings)
        self.parent = self.bind(parent, Node, optional=True)

    async def _start(self):
        assert isinstance(self.app, Sample)
        self.app.trace.append("+" + self.name)
        if self.settings.get("fail"):
            raise RuntimeError("failed")

    async def _close(self):
        assert isinstance(self.app, Sample)
        self.app.trace.append("-" + self.name)


class Message(Request):
    count: int = 1


@register("echo")
class Echo(BaseStep):
    input_model = Message
    node = Ref(Node)

    async def execute(self):
        ctx = self.context
        assert self.node.is_started
        assert not hasattr(self, "invoked")
        self.invoked = True
        if ctx.queue:
            for i in range(ctx.request.count):
                await ctx.emit(i)
        ctx.response.answer = self.node.name


class Sample(Application):
    spec = AppSpec("demo", "1")
    modules = (sys.modules[__name__],)

    def __init__(self, *, nodes=None, **kw):
        self.trace = []
        super().__init__(
            components={
                "node": nodes or {"child": {"backend": "node", "parent": "root"}, "root": {"backend": "node"}}
            },
            jobs={
                "say": {"steps": [{"backend": "echo", "node": "child"}]},
                "stream": {"backend": "stream", "steps": [{"backend": "echo", "node": "child"}]},
            },
            **kw,
        )


async def test_start_close_and_bounded_history():
    host = logging.getLogger("host")
    before = list(host.handlers)
    async with Sample(logger=host, job_history_limit=2) as app:
        assert app.logger is host
        assert app.trace == ["+root", "+child"]
        for _ in range(4):
            assert (await app.call("say")).answer == "child"
        assert len(app.job_manager.history.finished["say"]) == 2
        assert (await app.call("say", other=1)).metadata["error"]["code"] == "invalid_request"
        with pytest.raises(RuntimeError):
            app.registry.add("new", Echo)
    assert app.trace[-2:] == ["-child", "-root"]
    assert host.handlers == before


async def test_failure_cycle_borrowed():
    app = Sample(
        nodes={"child": {"backend": "node", "parent": "root", "fail": True}, "root": {"backend": "node"}}
    )
    with pytest.raises(RuntimeError):
        await app.start()
    assert app.trace == ["+root", "+child", "-child", "-root"]
    with pytest.raises(ValueError, match="cycle"):
        Sample(nodes={"child": {"backend": "node", "parent": "child"}})
    async with Sample() as host:
        node = host.graph.items["node", "root"]
        async with Sample(borrowed={"node": {"root": node}}) as child:
            assert child.trace == ["+child"]
        assert node.is_started
        await node.close()
        with pytest.raises(FlowError, match=r"borrowed node\.root"):
            await child.start()
        assert not node.is_started


async def test_lazy_lookup_includes_borrowed_nodes_once_without_starting_others():
    async with Sample() as host:
        node = host.graph.items["node", "root"]
        borrowed = {"node": {"root": node, "extra": host.graph.items["node", "child"]}}
        async with Sample(lazy_components=True, borrowed=borrowed) as app:
            assert app.graph.names("node") == ("child", "root", "extra")
            assert await app.graph.get("node", "root") is node
            assert not app.trace
            child = await app.graph.get("node", "child")
            assert child.parent is node
            assert await app.graph.get("node", "child") is child
            assert app.trace == ["+child"]
        assert node.is_started
        assert app.trace == ["+child", "-child"]


async def test_lazy_startup_can_call_a_job_with_another_dependency(monkeypatch):
    original = Node._start

    async def start(node):
        if node.name == "other":
            response = await node.app.call("say")
            assert response.answer == "child"
        await asyncio.sleep(0)
        await original(node)

    monkeypatch.setattr(Node, "_start", start)
    nodes = {
        "other": {"backend": "node"},
        "child": {"backend": "node", "parent": "root"},
        "root": {"backend": "node"},
    }
    async with Sample(lazy_components=True, nodes=nodes) as app:
        async with asyncio.timeout(2):
            await asyncio.gather(app.graph.get("node", "other"), app.graph.get("node", "other"))
        assert app.trace == ["+root", "+child", "+other"]
    assert app.trace[-3:] == ["-other", "-child", "-root"]


async def test_stream_backpressure_and_disconnect():
    async with Sample() as app:
        items = [item async for item in app.stream("stream", count=40)]
        assert [x.data for x in items[:-1]] == list(range(40))
        assert items[-1].event == "done"
        stream = app.stream("stream", count=999)
        await anext(stream)
        await asyncio.wait_for(stream.aclose(), timeout=1)
        assert not app.job_manager.handles
        assert app.job_manager.history.stats("stream")["cancelled"] == 1


async def test_visibility_and_scoped_machine_status(monkeypatch):
    monkeypatch.delenv("FLOWLLM_TOKEN", raising=False)
    monkeypatch.setenv("READER_TOKEN", "reader")
    access = {
        "tokens": {"READER_TOKEN": "reader"},
        "roles": {
            "reader": {"jobs": {"machine_status": {"sections": ["memory"]}, "help": {}, "version": {}}}
        },
    }
    app = Application(
        presets=["operations"],
        jobs={"machine_status": {"enable_serve": True}},
        service={"mcp": {"enabled": False}, "jobs": ["help", "machine_status"]},
        access=access,
    )
    async with (
        app,
        AsyncClient(
            transport=ASGITransport(app=HttpService(app).api),
            base_url="http://local",
            headers={"Authorization": "Bearer reader"},
        ) as c,
    ):
        assert (await c.post("/version")).status_code == 404
        assert (await c.post("/manage_service")).status_code == 404
        assert {d["name"] for d in (await c.post("/help")).json()["answer"]} == {"help", "machine_status"}
        value = (await c.post("/machine_status")).json()["answer"]
        assert set(value["sections"]) == {"memory"}
        assert value["sections"]["memory"]["data"]["total_bytes"] > 0
        assert (await c.post("/machine_status", json={"sections": ["cpu"]})).status_code == 403


async def test_scheduler_and_validation():
    steps = [{"backend": "version_step"}]
    jobs = {
        "timer": {"backend": "cron", "init_steps": steps, "cron_steps": steps, "cron": "0 * * * *"},
        "loop": {"backend": "background", "steps": steps, "interval": 0.01},
    }
    async with Application(jobs=jobs, scheduler=True) as app:
        await asyncio.sleep(0.05)
        assert not (await app.call("timer")).success
        assert app.job_manager.history.stats("timer")["succeeded"] == 1
        assert app.job_manager.history.stats("loop")["succeeded"] >= 1
    with pytest.raises(ValueError, match=r"service\.backend"):
        Application(service={"backend": "mcp"})
    with pytest.raises(ValueError, match="Cron needs cron and cron_steps"):
        Application(jobs={"bad": {"backend": "cron", "steps": steps}})


async def test_plugin_scope_and_no_replacements(monkeypatch):
    from types import SimpleNamespace

    from flowllm.plugin import manager

    entry = SimpleNamespace(dist=SimpleNamespace(version="1.0"), module="flowllm")
    monkeypatch.setattr(manager, "discover", lambda: {"demo": entry})
    defaults = {"jobs": {"demo": {"steps": [{"backend": "version_step"}]}}}
    monkeypatch.setattr(manager, "manifest", lambda entry: {"application_defaults": defaults})
    async with Application(plugins=["demo"]) as app:
        assert (await app.call("demo")).success
    assert "demo" not in Application().config.jobs
    defaults["jobs"]["version"] = defaults["jobs"]["demo"]
    with pytest.raises(ValueError, match="duplicate job"):
        Application(plugins=["demo"])


def test_plugin_discovery_is_lazy_and_scoped_to_one_plan(tmp_path, monkeypatch):
    from types import SimpleNamespace
    from unittest.mock import Mock

    from flowllm.plugin import manager

    dist = SimpleNamespace(version="1", locate_file=tmp_path.joinpath)
    plugins = {}
    for name in ("alpha", "beta"):
        (tmp_path / name).mkdir()
        (tmp_path / name / "plugin.yaml").write_text("api_version: 1\n")
        plugins[name] = SimpleNamespace(module=name, dist=dist)
    discover = Mock(return_value=plugins)
    monkeypatch.setattr(manager, "discover", discover)
    Application()
    discover.assert_not_called()
    assert set(Application(plugins=list(plugins)).plugins.loaded) == set(plugins)
    discover.assert_called_once_with()
    (tmp_path / "alpha/plugin.yaml").write_text("api_version: 1\napi_version: 1\n")
    with pytest.raises(FlowError, match="line 2"):
        Application(plugins=["alpha"])
    assert discover.call_count == 2
