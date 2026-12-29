"""Section selection shared by the Machine component and its Job."""

from typing import Literal

from pydantic import Field, field_validator

from flowllm import Request

Section = Literal["system", "cpu", "memory", "swap", "gpu", "disk", "network"]


class MachineStatusRequest(Request):
    sections: list[Section] | None = Field(None, min_length=1)

    @field_validator("sections")
    @classmethod
    def unique(cls, sections):
        if sections and len(set(sections)) != len(sections):
            raise ValueError("duplicate section")
        return sections
