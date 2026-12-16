from ...core.registry import register
from ...schema import ManagePluginsRequest
from .. import BaseStep


@register("manage_plugins_step")
class ManagePluginsStep(BaseStep):
    required_job = "manage_plugins"
    input_model = ManagePluginsRequest

    async def execute(self):
        ctx = self.context
        ctx.response.answer = await ctx.app.plugins.inspect(ctx.request, caller=ctx.caller)
