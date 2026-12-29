"""Section names, validated requests and individual probe results."""

from typing import Literal, get_args

from pydantic import Field, field_validator

from flowllm import Request

Section = Literal["system", "cpu", "memory", "swap", "gpu", "disk", "network"]
ProbeResult = tuple[
    Literal["ok", "partial", "unavailable", "unsupported"], dict | list[dict] | None, str | None
]


class MachineStatusRequest(Request):
    sections: list[Section] | None = Field(None, min_length=1, json_schema_extra={"uniqueItems": True})

    @field_validator("sections")
    @classmethod
    def unique(cls, sections):
        if sections and len(set(sections)) != len(sections):
            raise ValueError("duplicate section")
        return sections

    @property
    def selected_sections(self) -> tuple[Section, ...]:
        return tuple(self.sections) if self.sections is not None else get_args(Section)
