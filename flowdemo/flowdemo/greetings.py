"""Two jobs share one greeting catalog."""

from typing import ClassVar, Literal

from pydantic import Field
from reme.app import BaseComponent, BaseStep, Ref, Request, register

__all__ = ["GreetStep", "Greeter", "LanguagesStep"]


@register("local")
class Greeter(BaseComponent):
    component_type = "greeter"
    templates: ClassVar = {"en": "Hello, {name}!", "zh": "你好，{name}！"}  # noqa: RUF001

    def greet(self, name: str, language: str = "en") -> str:
        return self.templates[language].format(name=name)


class GreetRequest(Request):
    name: str = Field(default="flowllm", min_length=1)
    language: Literal["en", "zh"] = "en"


@register("greet_step")
class GreetStep(BaseStep):
    input_model = GreetRequest
    greeter = Ref(Greeter)

    async def execute(self, ctx):
        return self.greeter.greet(ctx.request.name, ctx.request.language)


@register("languages_step")
class LanguagesStep(BaseStep):
    greeter = Ref(Greeter)

    async def execute(self, ctx):
        return list(self.greeter.templates)
