from ...components.machine import MachineComponent
from ...core.registry import register
from ...schema import FlowError, MachineStatusRequest
from .. import BaseStep, Ref


@register("machine_status_step")
class MachineStatusStep(BaseStep):
    required_job = "machine_status"
    input_model = MachineStatusRequest
    machine = Ref(MachineComponent)

    async def execute(self):
        ctx = self.context
        sections = ctx.request.sections
        allowed = ctx.caller.options("machine_status").get("sections")
        if allowed is not None:
            if not allowed or set(sections or ()) - set(allowed):
                raise FlowError("forbidden")
            sections = sections or allowed
        ctx.response.answer = await self.machine.status(sections)
