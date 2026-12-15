from ...schema import ManageComponentsRequest
from .. import BaseStep


class ManageComponentsStep(BaseStep):
    input_model = ManageComponentsRequest

    async def execute(self):
        ctx = self.context
        ctx.response.answer = await ctx.app.graph.inspect(ctx.request, caller=ctx.caller)
