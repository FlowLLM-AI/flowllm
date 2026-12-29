"""Read host metrics for the requested sections."""

from flowllm import BaseStep, Ref, register

from ..components import Machine
from ..schema import MachineStatusRequest


@register("machine_status_step")
class MachineStatusStep(BaseStep):
    input_model = MachineStatusRequest
    machine = Ref(Machine)

    async def execute(self, ctx):
        return await self.machine.status(ctx.request.sections)
