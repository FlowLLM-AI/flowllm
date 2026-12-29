"""List the available languages and greet a person."""

from typing import Literal

from pydantic import Field

from flowllm import BaseStep, JobContext, Ref, Request, register

from ..components import Greeter


class GreetRequest(Request):
    name: str = Field(default="flowllm", min_length=1)
    language: Literal["en", "zh"] = "en"


@register("greet_step")
class GreetStep(BaseStep):
    input_model = GreetRequest
    greeter = Ref(Greeter)

    async def execute(self, ctx: JobContext[GreetRequest]):
        return self.greeter.greet(ctx.request.name, ctx.request.language)


@register("languages_step")
class LanguagesStep(BaseStep):
    greeter = Ref(Greeter)

    async def execute(self, ctx):
        return list(self.greeter.templates)
