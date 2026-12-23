import asyncio
from copy import deepcopy
from time import monotonic
from types import MappingProxyType

from ..core.access.policy import MANAGEMENT, current_caller, current_execution, visible
from ..core.context import RuntimeContext
from ..jobs import StreamJob
from ..schema import FlowError, Response
from .history import JobHistory


class JobManager:
    def __init__(self, app):
        self.app = app
        self.jobs = {
            name: app.registry.get("job", cfg.mode)(app, name, cfg) for name, cfg in app.config.jobs.items()
        }
        self.history = JobHistory(app.config.job_history_limit)
        self.handles = {}
        self.restarts = {}
        self._restarting = {}

    def public(self, caller):
        return {n: j for n, j in self.jobs.items() if visible(self.app, caller, j)}

    def get_visible(self, name, caller):
        job = self.jobs.get(name)
        return job if job and visible(self.app, caller, job) else None

    async def call(self, name, params, caller):
        job = self.get_visible(name, caller)
        if not job:
            return Response().fail(FlowError("not_found"))
        if isinstance(job, StreamJob):
            return Response().fail(FlowError("use_stream"))
        return await self.call_visible(job, params, caller)

    async def call_visible(self, job, params, caller):
        """Run an already authorized job in its own cancellable task."""
        return await asyncio.create_task(self.execute(job, params, caller))

    async def execute(self, job, params, caller, phase="call", queue=None, due=None, prepared=None):
        if not self.app.started:
            return Response().fail(FlowError("not_started"))
        started = monotonic()
        record = self.history.start(job.name, phase, self.app.worker_id, current_execution.get())
        if due:
            record["scheduled_at"] = due
        origin = {k: record[k] for k in ("job", "worker_id", "execution_id", "request_id", "phase")}
        eid = record["execution_id"]
        response = Response(metadata=origin.copy())
        scope = current_caller.set(caller)
        trace = current_execution.set(record)
        self.app.events.publish("job.started", origin)
        state = "failed"
        try:
            if self.app.schedules.drained and job.name not in MANAGEMENT | {
                "health_check",
                "version",
                "help",
            }:
                raise FlowError("draining")
            req, action = prepared if prepared is not None else job.prepare_call(params, caller)
            if action is not None:
                response.metadata["action"] = action
            args = req if isinstance(req, dict) else req.model_dump()
            ctx = RuntimeContext(self.app, caller, req, MappingProxyType(args), response, record, queue=queue)
            self.handles[eid] = (asyncio.current_task(), ctx)
            await job.run(ctx)
            if response.success:
                state = "succeeded"
            elif "error" not in response.metadata:
                response.fail(FlowError("failed"))
            if record["task_ids"]:
                response.metadata["task_ids"] = record["task_ids"].copy()
        except asyncio.CancelledError:
            state = "cancelled"
            # A management request cancels only this run. Shutdown and caller cancellation propagate.
            handle = self.handles.get(eid)
            if not self.app.started or not handle or not handle[1].cancelled.is_set():
                raise
            # A simultaneous restart also cancels the supervisor awaiting this run.
            if handle[0].cancelling() > 1:
                raise
            response.metadata["cancelled"] = True
            response.fail(FlowError("cancelled"))
        except FlowError as error:
            response.fail(error)
        except Exception as error:
            self.app.logger.error(
                "job=%s execution=%s step=%s error=%s",
                job.name,
                eid,
                record.get("step"),
                type(error).__name__,
            )
            response.fail(FlowError("internal_error"))
        finally:
            self.handles.pop(eid, None)
            self.history.finish(record, started, state)
            response.metadata.update(origin, duration_ms=record["duration_ms"])
            if not response.success:
                record["error"] = response.metadata.get("error", {}).get("code", "failed")
            self.app.events.publish("job." + state, origin, duration_ms=record["duration_ms"])
            current_caller.reset(scope)
            current_execution.reset(trace)
        return response

    async def start(self):
        await self.app.schedules.restore()
        self.app.schedules.start()

    async def close(self):
        timers = self.app.schedules.timers.values()
        tasks = {t.loop for t in timers if t.loop}
        for task, ctx in self.handles.values():
            ctx.cancelled.set()
            tasks.add(task)
        tasks.discard(asyncio.current_task())
        for t in tasks:
            t.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        for timer in timers:
            timer.loop = None

    def summary(self, j):
        states = {t.describe()["state"] for t in self.app.schedules.for_job(j.name)}
        # A disabled timer must not make a paused job look active. Jobs without timers run on demand.
        priority = ("active", "failed", "paused", "stopped", "completed", "disabled")
        state = next((value for value in priority if value in states), "active")
        return {
            "name": j.name,
            "mode": j.config.mode,
            "state": state if j.config.enabled else "disabled",
            "worker_id": self.app.worker_id,
        }

    async def manage(self, req, caller):
        action = req.action
        name = getattr(req, "name", None)
        jobs = {n: j for n, j in self.jobs.items() if caller.allows("manage_jobs", target=n)}
        if name and name not in jobs:
            raise FlowError("not_found")
        expected = getattr(req, "expected_worker_id", None)
        if expected and expected != self.app.worker_id:
            raise FlowError("stale_worker")
        h = self.history
        if action == "stats":
            return [h.stats(n) for n in ([name] if name else jobs)]
        if action in ("list", "running", "history"):
            if action == "list":
                rows = [self.summary(j) for j in jobs.values() if not req.mode or j.config.mode == req.mode]
            elif action == "running":
                rows = [d for d in h.active.values() if d["job"] in jobs and (not name or name == d["job"])]
            else:
                rows = [
                    d
                    for d in h.finished[name]
                    if not req.execution_id or d["execution_id"] == req.execution_id
                ]
            if getattr(req, "state", None):
                rows = [r for r in rows if r["state"] == req.state]
            return deepcopy(page(rows, req))
        job = jobs[name]
        if action == "get":
            summary = self.summary(job)
            return dict(
                summary,
                steps=[s.backend for s in job.config.steps],
                schedules=[t.describe() for t in self.app.schedules.for_job(name)],
                last_execution=deepcopy(next(iter(h.finished[name]), None)),
            )
        if name in MANAGEMENT or not job.config.enabled:
            raise FlowError("unsupported_action")
        if action in ("pause", "resume") and self.app.schedules.for_job(name):
            await self.app.schedules.set_paused(name, action == "pause")
            return self.summary(job)
        if action == "cancel":
            item = self.handles.get(req.execution_id)
            if not item or item[1].execution["job"] != name:
                raise FlowError("not_found")
            task, ctx = item
            if ctx.execution["phase"] == "init" or not (
                job.config.cancellable or job.config.mode == "stream" or ctx.execution["phase"] == "scheduled"
            ):
                raise FlowError("unsupported_action")
            ctx.cancelled.set()
            task.cancel()
            return {"state": "cancelling", "execution_id": req.execution_id}
        if action == "restart" and self.app.schedules.for_job(name) and self.app.scheduler:
            key = caller.subject, req.request_key
            if not self.app.scope.allows(name):
                raise FlowError("forbidden")
            async with self.app.schedules.locks[name]:
                if self._restarting.get(key, self.restarts.get(key, name)) != name:
                    raise FlowError("request_conflict")
                if key in self.restarts:
                    return self.summary(job)
                # Reserve before waiting. Other jobs use different locks but share request keys.
                self._restarting[key] = name
                try:
                    timers = [t for t in self.app.schedules.for_job(name) if t.config.enabled]
                    running = [t.loop for t in timers if t.loop and not t.loop.done()]
                    for task in running:
                        task.cancel()
                    if running and (await asyncio.wait(running, timeout=10))[1]:
                        raise FlowError("stop_timeout")
                    for timer in timers:
                        timer.start()
                    if len(self.restarts) >= 1024:
                        self.restarts.pop(next(iter(self.restarts)))
                    self.restarts[key] = name
                    return self.summary(job)
                finally:
                    del self._restarting[key]
        raise FlowError("unsupported_action")


def page(rows, req):
    if req.cursor and not req.cursor.isdecimal():
        raise FlowError("invalid_request", "cursor")
    offset = int(req.cursor or 0)
    end = offset + req.limit
    return {"items": rows[offset:end], "next_cursor": str(end) if end < len(rows) else None}
