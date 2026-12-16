import asyncio
from contextvars import Context
from copy import deepcopy
from time import monotonic
from types import MappingProxyType

from ..jobs import StreamJob
from ..schema import FlowError, Response
from .context import RuntimeContext
from .history import JobHistory
from .scope import MANAGEMENT, Caller, current_caller, current_execution, visible


class JobManager:
    def __init__(self, app):
        self.app = app
        self.jobs = {
            name: app.registry.get("job", cfg.backend)(app, name, cfg)
            for name, cfg in app.config.jobs.items()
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
            await job.run(ctx, phase)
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
            if job.loop and job.loop.cancelling():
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

    async def scheduled(self, job, phase, due=None):
        lock = self.app.schedules.locks["group:" + (job.config.lock_group or job.name)]
        async with lock:
            if self.app.schedules.blocked(job.name):
                return Response(success=False)
            caller = Caller("scheduler").within(self.app.scope)
            if phase == "init":
                return await self.execute(job, {}, caller, phase)
            # The scheduler owns the loop. Give each cancellable run its own task.
            return await asyncio.create_task(self.execute(job, {}, caller, phase, due=due))

    async def start(self):
        await self.app.schedules.restore()
        self.start_loops()

    def start_loops(self):
        for j in self.jobs.values():
            if j.config.enabled and hasattr(j, "supervise") and self.app.scope.allows(j.name):
                self._start_loop(j)

    def _start_loop(self, job):
        job.next_run = job.schedule_error = None
        job.completed = False
        job.loop = asyncio.create_task(job.supervise(), name=job.name, context=Context())

        def finished(task):
            if not task.cancelled() and (error := task.exception()):
                if task is job.loop:
                    job.schedule_error = type(error).__name__
                self.app.logger.error("scheduler job=%s error=%s", job.name, type(error).__name__)

        job.loop.add_done_callback(finished, context=Context())

    async def close(self):
        tasks = {j.loop for j in self.jobs.values() if j.loop}
        for task, ctx in self.handles.values():
            ctx.cancelled.set()
            tasks.add(task)
        tasks.discard(asyncio.current_task())
        for t in tasks:
            t.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        for j in self.jobs.values():
            j.loop = None

    def summary(self, j):
        status = "active"
        if not j.config.enabled:
            status = "disabled"
        elif j.schedule_error:
            status = "failed"
        elif j.completed:
            status = "completed"
        elif self.app.schedules.blocked(j.name):
            status = "paused"
        elif hasattr(j, "supervise") and (not j.loop or j.loop.done()):
            status = "stopped"
        return {"name": j.name, "backend": j.config.backend, "state": status, "worker_id": self.app.worker_id}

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
                rows = [
                    self.summary(j)
                    for j in jobs.values()
                    if not req.backend or j.config.backend == req.backend
                ]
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
                steps=[s["backend"] for s in job.config.steps],
                init_steps=[s["backend"] for s in job.config.init_steps],
                cron_steps=[s["backend"] for s in job.config.cron_steps],
                schedule={
                    "state": summary["state"],
                    "cron": job.config.cron,
                    "error": job.schedule_error,
                    "timezone": self.app.config.timezone,
                    "next_run_at": job.next_run and job.next_run.isoformat(),
                },
                last_execution=deepcopy(next(iter(h.finished[name]), None)),
            )
        if name in MANAGEMENT or not job.config.enabled:
            raise FlowError("unsupported_action")
        if action in ("pause", "resume") and job.config.backend == "cron":
            await self.app.schedules.set_paused(name, action == "pause")
            return self.summary(job)
        if action == "cancel":
            item = self.handles.get(req.execution_id)
            if not item or item[1].execution["job"] != name:
                raise FlowError("not_found")
            task, ctx = item
            if ctx.execution["phase"] == "init" or not (
                job.config.cancellable or job.config.backend in {"stream", "background"}
            ):
                raise FlowError("unsupported_action")
            ctx.cancelled.set()
            task.cancel()
            return {"state": "cancelling", "execution_id": req.execution_id}
        if action == "restart" and job.config.backend == "background" and self.app.scheduler:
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
                    if job.loop and not job.loop.done():
                        job.loop.cancel()
                        done, _ = await asyncio.wait([job.loop], timeout=10)
                        if not done:
                            raise FlowError("stop_timeout")
                    self._start_loop(job)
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
