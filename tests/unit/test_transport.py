"""Check JSON, SSE and request cancellation on the public HTTP route."""

import asyncio
import json
import sys

import pytest
from httpx import ASGITransport, AsyncClient

from flowllm import Application, BaseStep, FlowError, HttpService, Request, register


class Input(Request):
    text: str = "message"


@register("produce")
class Produce(BaseStep):
    input_model = Input

    async def execute(self, ctx):
        ctx.app.count += 1
        await ctx.emit(ctx.request.text)
        if ctx.request.text == "fail":
            raise FlowError("example")
        if ctx.request.text == "wait":
            ctx.app.entered.set()
            try:
                await ctx.app.release.wait()
            finally:
                ctx.app.cleaned.set()
        return {"text": ctx.request.text}


class Service(Application):
    backends = (sys.modules[__name__],)

    def __init__(self, cancel=True):
        super().__init__(
            service={"mcp": {"enabled": False}},
            jobs={
                "produce": {"steps": [{"backend": "produce"}], "cancel_on_disconnect": cancel},
                "secret": {"steps": [{"backend": "produce"}], "expose": False},
            },
        )
        self.count = 0
        self.entered = asyncio.Event()
        self.release = asyncio.Event()
        self.cleaned = asyncio.Event()


async def test_single_token_and_hidden_job(monkeypatch):
    monkeypatch.setenv("FLOWLLM_TOKEN", "test")
    async with (
        Service() as app,
        AsyncClient(transport=ASGITransport(app=HttpService(app).api), base_url="http://test") as client,
    ):
        for headers in ({}, {"Authorization": "Bearer wrong"}):
            assert (await client.post("/jobs/produce", headers=headers)).status_code == 401
        client.headers.update({"Authorization": "Bearer test"})
        assert (await client.post("/jobs/produce")).status_code == 200
        assert (await client.post("/jobs/secret")).status_code == 404
        assert (await client.post("/jobs/help", json={"name": "secret"})).status_code == 404
        assert (await client.post("/produce")).status_code == 404
        assert (await client.post("/api/produce")).status_code == 404
        assert (await app.call("secret")).success
        assert app.count == 2


async def test_json_and_events(monkeypatch):
    monkeypatch.delenv("FLOWLLM_TOKEN", raising=False)
    async with (
        Service() as app,
        AsyncClient(transport=ASGITransport(app=HttpService(app).api), base_url="http://test") as client,
    ):
        result = (await client.post("/jobs/produce")).json()
        assert result["answer"] == {"text": "message"}
        client.headers.update({"accept": "text/event-stream"})
        invalid = await client.post("/jobs/produce", json={"bad": 1})
        assert invalid.status_code == 422
        assert not invalid.json()["success"]
        for text in ("message", "fail"):
            reply = await client.post("/jobs/produce", json={"text": text})
            chunks = [json.loads(s.removeprefix("data: ")) for s in reply.text.splitlines() if s]
            assert [c["event"] for c in chunks] == ["data", "done"]
            assert chunks[0]["data"] == text
            assert chunks[1]["data"]["success"] == (text == "message")
        assert app.count == 3
        assert len(app.job_manager.history.finished["produce"]) == 3
        version = await client.post("/jobs/version")
        assert version.text.count('"event":"done"') == 1


@pytest.mark.parametrize("cancel", [False, True])
@pytest.mark.parametrize("accept", [b"text/event-stream", b"application/json"])
async def test_disconnect(monkeypatch, cancel, accept):
    monkeypatch.delenv("FLOWLLM_TOKEN", raising=False)
    async with Service(cancel) as app:
        queue = asyncio.Queue()
        queue.put_nowait({"type": "http.request", "body": b'{"text":"wait"}', "more_body": False})
        sent = []

        async def send(message):
            sent.append(message)

        scope = {
            "type": "http",
            "asgi": {"version": "3.0", "spec_version": "2.3"},
            "method": "POST",
            "path": "/jobs/produce",
            "headers": [(b"accept", accept)],
            "query_string": b"",
            "scheme": "http",
            "http_version": "1.1",
        }
        request = asyncio.create_task(HttpService(app).api(scope, queue.get, send))
        await asyncio.wait_for(app.entered.wait(), 2)
        queue.put_nowait({"type": "http.disconnect"})
        await asyncio.wait_for(request, 2)
        if cancel:
            await asyncio.wait_for(app.cleaned.wait(), 2)
        else:
            assert not app.cleaned.is_set()
            app.release.set()
            await asyncio.wait_for(app.cleaned.wait(), 2)
        assert app.count == 1
