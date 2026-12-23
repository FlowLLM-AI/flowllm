from ..schema import FlowError


class TaskClient:
    def __init__(self, ctx):
        self.ctx = ctx

    async def submit(self, name, *, args, request_key):
        ctx = self.ctx
        job = ctx.execution["job"]
        if name not in ctx.app.config.jobs[job].tasks or not ctx.caller.allows(job):
            raise FlowError("forbidden")
        if not isinstance(request_key, str) or not request_key.strip() or len(request_key) > 512:
            raise FlowError("invalid_request", "request_key")
        if not ctx.app.daemon:
            raise FlowError("daemon_unavailable")
        return await ctx.app.daemon.submit(name, args, request_key, caller=ctx.caller)

    async def _manage(self, action, task_id, **params):
        ctx = self.ctx
        job = ctx.app.config.jobs[ctx.execution["job"]]
        if action != "get" and job.effect not in {"manage", "write"}:
            raise FlowError("forbidden")
        if not ctx.caller.allows("manage_task", action):
            raise FlowError("forbidden")
        if not ctx.app.daemon:
            raise FlowError("daemon_unavailable")
        result = await ctx.app.call("manage_task", action=action, task_id=task_id, **params)
        if not result.success:
            raise FlowError(**result.metadata["error"])
        return result.answer

    async def get(self, task_id):
        return await self._manage("get", task_id)

    async def stop(self, task_id, *, grace_seconds=10):
        return await self._manage("stop", task_id, grace_seconds=grace_seconds)

    async def retry(self, task_id, *, request_key):
        return await self._manage("retry", task_id, request_key=request_key)

    async def acknowledge(self, task_id):
        ctx = self.ctx
        if ctx.app.config.jobs[ctx.execution["job"]].effect not in {"manage", "write"}:
            raise FlowError("forbidden")
        await self.get(task_id)
        return await ctx.app.daemon.acknowledge(task_id, caller=ctx.caller)
