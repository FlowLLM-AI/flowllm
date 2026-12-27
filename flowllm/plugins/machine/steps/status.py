"""Validate section names before scheduling probes."""

from pydantic import Field, field_validator
from reme.app import BaseStep, Ref, Request, register

from ..components.local import Machine, Section


class MachineStatusRequest(Request):
    sections: list[Section] | None = Field(None, min_length=1)

    @field_validator("sections")
    @classmethod
    def unique(cls, sections):
        if sections and len(set(sections)) != len(sections):
            raise ValueError("duplicate section")
        return sections


@register("machine_status_step")
class MachineStatusStep(BaseStep):
    input_model = MachineStatusRequest
    machine = Ref(Machine)

    async def execute(self, ctx):
        return await self.machine.status(ctx.request.sections)
