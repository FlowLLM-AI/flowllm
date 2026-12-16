from ...components import DaemonClient
from ...core.registry import register
from ...schema import ManageTaskRequest
from .. import BaseStep, Ref


@register("manage_task_step")
class ManageTaskStep(BaseStep):
    required_job = "manage_task"
    input_model = ManageTaskRequest
    daemon_client = Ref(DaemonClient)

    async def execute(self):
        ctx = self.context
        ctx.response.answer = await self.daemon_client.manage_task(ctx.request, caller=ctx.caller)
