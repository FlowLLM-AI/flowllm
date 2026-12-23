from ...core.registry import register
from ...schema import FlowError, Request
from .. import BaseStep


class Help(Request):
    name: str | None = None


@register("help_step")
class HelpStep(BaseStep):
    input_model = Help

    async def execute(self, ctx):
        jobs = ctx.app.job_manager.public(ctx.caller)
        name = ctx.request.name
        if name and name not in jobs:
            raise FlowError("not_found")
        ctx.response.answer = [
            {
                "name": n,
                "description": j.config.description,
                "parameters": j.schema(ctx.caller),
                "mode": j.config.mode,
                "result": j.output.json_schema() if j.output else {},
                "event": j.event.json_schema() if j.event else {},
            }
            for n, j in jobs.items()
            if not name or name == n
        ]
