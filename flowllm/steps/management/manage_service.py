from ...components import DaemonClient
from ...core.registry import register
from ...schema import ManageServiceRequest
from .. import BaseStep, Ref


@register("manage_service_step")
class ManageServiceStep(BaseStep):
    required_job = "manage_service"
    input_model = ManageServiceRequest
    daemon_client = Ref(DaemonClient)

    async def execute(self):
        ctx = self.context
        ctx.response.answer = await self.daemon_client.manage_service(ctx.request, caller=ctx.caller)
        if ctx.request.action in {"drain", "resume"}:
            ctx.app.schedules.drained = ctx.response.answer["drained"]
