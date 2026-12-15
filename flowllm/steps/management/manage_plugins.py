from ...schema import ManagePluginsRequest
from .. import BaseStep


class ManagePluginsStep(BaseStep):
    input_model = ManagePluginsRequest

    async def execute(self):
        ctx = self.context
        ctx.response.answer = await ctx.app.plugins.inspect(ctx.request, caller=ctx.caller)
