from ...core.registry import register
from ...schema import ManageComponentsRequest
from .. import BaseStep


@register("manage_components_step")
class ManageComponentsStep(BaseStep):
    required_job = "manage_components"
    input_model = ManageComponentsRequest

    async def execute(self):
        ctx = self.context
        ctx.response.answer = await ctx.app.graph.inspect(ctx.request, caller=ctx.caller)
