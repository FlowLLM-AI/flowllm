from ...schema import ManageJobsRequest
from .. import BaseStep


class ManageJobsStep(BaseStep):
    input_model = ManageJobsRequest

    async def execute(self):
        ctx = self.context
        ctx.response.answer = await ctx.app.job_manager.manage(ctx.request, caller=ctx.caller)
