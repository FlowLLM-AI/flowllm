"""Validate the greeting inputs."""

from typing import Literal

from pydantic import Field

from flowllm import Request


class GreetRequest(Request):
    name: str = Field(default="flowllm", min_length=1)
    language: Literal["en", "zh"] = "en"
