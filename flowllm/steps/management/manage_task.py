from ...components import DaemonClient
from ...schema import ManageTaskRequest
from .. import BaseStep, Ref


class ManageTaskStep(BaseStep):
    input_model = ManageTaskRequest
    daemon_client = Ref(DaemonClient)

    async def execute(self):
        ctx = self.context
        ctx.response.answer = await self.daemon_client.manage_task(ctx.request, caller=ctx.caller)
