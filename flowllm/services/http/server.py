import json
from contextlib import AsyncExitStack, asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, StreamingResponse
from starlette.background import BackgroundTask
from starlette.routing import Route

from ...jobs import StreamJob
from ...schema import FlowError, Response
from ..auth import Access
from ..mcp import MCPMount
from .sse import events
from .web import CHALLENGE, mount_web

STATUS = {
    "invalid_request": 422,
    "too_large": 413,
    "not_started": 503,
    "unauthenticated": 401,
    "forbidden": 403,
    "not_found": 404,
    "request_conflict": 409,
    "stale_worker": 409,
    "queue_full": 429,
    "capacity_exceeded": 422,
    "unavailable": 503,
    "not_ready": 503,
    "daemon_unavailable": 503,
    "draining": 503,
    "outcome_unknown": 504,
    "internal_error": 500,
}


class HttpService:
    def __init__(self, app):
        self.app = app
        self.access = Access(app)
        cfg = app.config.service
        self.mcp = MCPMount(app, self.access) if cfg.mcp.enabled else None
        self.api = FastAPI(lifespan=self.lifespan, docs_url=None, redoc_url=None, openapi_url=None)
        if self.mcp:
            self.api.router.routes.append(Route(cfg.mcp.path, endpoint=self.mcp, include_in_schema=False))
        self.api.add_api_route("/jobs/{job_name}", self.dispatch, methods=["POST"])
        if cfg.web.enabled:
            self.api.add_api_route("/api/{job_name}", self.dispatch, methods=["POST"])
            mount_web(self.api, app, self.access)

    @asynccontextmanager
    async def lifespan(self, api):
        async with AsyncExitStack() as stack:
            await stack.enter_async_context(self.app)
            if self.mcp:
                await self.mcp.enter(stack)
            yield

    async def dispatch(self, job_name: str, request: Request):
        background = None
        status = 200
        web = request.scope["route"].path == "/api/{job_name}"
        try:
            caller = self.access.authenticate(request.headers, "web" if web else "http")
            job = self.app.job_manager.get_visible(job_name, caller)
            if not job:
                raise FlowError("not_found")
            try:
                if web:
                    body = bytearray()
                    async for chunk in request.stream():
                        if len(body) + len(chunk) > self.app.config.service.web.max_body_bytes:
                            raise FlowError("too_large")
                        body.extend(chunk)
                    params = json.loads(body) if body else {}
                else:
                    params = await request.json() if await request.body() else {}
            except ValueError:
                raise FlowError("invalid_request") from None
            if not isinstance(params, dict):
                raise FlowError("invalid_request")
            if isinstance(job, StreamJob):
                if not self.app.started:
                    raise FlowError("not_started")
                if self.app.schedules.drained:
                    raise FlowError("draining")
                prepared = job.prepare_call(params, caller)
                return StreamingResponse(
                    events(job.stream(params, caller, prepared=prepared)), media_type="text/event-stream"
                )
            restart = job_name == "manage_service" and params.get("action") == "restart"
            if restart and "if-match" in request.headers:
                wid = request.headers["if-match"].strip('"')
                if params.setdefault("expected_worker_id", wid) != wid:
                    raise FlowError("stale_worker")
            result = await self.app.job_manager.call_visible(job, params, caller)
            if restart and result.success:
                status = 202
                if result.answer.get("state") == "reserved":
                    background = BackgroundTask(
                        self.app.daemon.internal, "confirm", restart_id=result.answer["restart_id"]
                    )
        except FlowError as exc:
            result = Response().fail(exc)
        if not result.success:
            status = STATUS.get(result.metadata["error"]["code"], 400)
        if web:
            result.metadata = {
                k: v for k, v in result.metadata.items() if k in {"request_id", "error", "duration_ms"}
            }
        return JSONResponse(
            result.model_dump(mode="json"),
            status_code=status,
            background=background,
            headers=({"Cache-Control": "no-store", **(CHALLENGE if status == 401 else {})} if web else None),
        )
