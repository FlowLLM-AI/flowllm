"""List the available languages and greet a person."""

from flowllm import BaseStep, JobContext, Ref, register

from ..components.greeter import BaseGreeter
from ..schema import GreetRequest


@register("greet_step")
class GreetStep(BaseStep):
    input_model = GreetRequest
    greeter = Ref(BaseGreeter)

    async def execute(self, ctx: JobContext[GreetRequest]) -> str:
        return self.greeter.greet(ctx.request.name, ctx.request.language)


@register("languages_step")
class LanguagesStep(BaseStep):
    greeter = Ref(BaseGreeter)

    async def execute(self, ctx: JobContext) -> list[str]:
        return self.greeter.languages()
