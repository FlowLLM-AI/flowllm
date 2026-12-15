import asyncio
from contextlib import AsyncExitStack, aclosing, asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, StreamingResponse
from starlette.background import BackgroundTask
from starlette.routing import Route

from ..core.scope import visible
from ..jobs import StreamJob
from ..schema import FlowError, Response
from .access import Access
from .mcp import MCPMount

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
    "daemon_unavailable": 503,
    "draining": 503,
    "outcome_unknown": 504,
    "internal_error": 500,
}


async def events(iterator):
    async with aclosing(iterator):
        pending = None
        try:
            while True:
                if not pending:
                    pending = asyncio.create_task(anext(iterator))
                if not (await asyncio.wait([pending], timeout=15))[0]:
                    yield ": ping\n\n"
                    continue
                item = pending.result()
                pending = None
                if item.event == "done":
                    yield "data: [DONE]\n\n"
                    return
                yield "data: " + item.model_dump_json() + "\n\n"
        finally:
            if pending:
                pending.cancel()
                await asyncio.gather(pending, return_exceptions=True)


class HttpService:
    def __init__(self, app):
        self.app = app
        self.access = Access(app)
        cfg = app.config.service
        self.mcp = MCPMount(app, self.access) if cfg.mcp.enabled else None
        self.api = FastAPI(lifespan=self.lifespan, docs_url=None, redoc_url=None, openapi_url=None)
        if self.mcp:
            self.api.router.routes.append(Route(cfg.mcp.path, endpoint=self.mcp, include_in_schema=False))
        self.api.add_api_route("/{job_name}", self.dispatch, methods=["POST"])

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
        try:
            caller = self.access.authenticate(request.headers, "http")
            job = self.app.job_manager.jobs.get(job_name)
            if not job or not visible(self.app, caller, job):
                raise FlowError("not_found")
            try:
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
            result = await self.app.job_manager.call(job_name, params, caller)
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
        return JSONResponse(result.model_dump(mode="json"), status_code=status, background=background)
