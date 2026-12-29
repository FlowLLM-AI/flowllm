"""Read host metrics for the requested sections."""

from flowllm import BaseStep, JobContext, Ref, register

from ..components.machine import BaseMachine
from ..schema import MachineStatusRequest


@register("machine_status_step")
class MachineStatusStep(BaseStep):
    input_model = MachineStatusRequest
    machine = Ref(BaseMachine)

    async def execute(self, ctx: JobContext[MachineStatusRequest]):
        return await self.machine.collect(ctx.request)
