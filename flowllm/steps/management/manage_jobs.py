from ...core.registry import register
from ...schema import ManageJobsRequest
from .. import BaseStep


@register("manage_jobs_step")
class ManageJobsStep(BaseStep):
    required_job = "manage_jobs"
    input_model = ManageJobsRequest

    async def execute(self):
        ctx = self.context
        ctx.response.answer = await ctx.app.job_manager.manage(ctx.request, caller=ctx.caller)
