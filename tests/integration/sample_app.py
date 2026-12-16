import asyncio
import os

from pydantic import Field

from flowllm import Application, AppSpec, BaseStep, BaseTask, Ref, Request
from flowllm.components import DaemonClient


class Count(Request):
    steps: int = 300


class Counter(BaseTask):
    direct = True
    retryable = True
    input_model = Count

    async def run(self, ctx, args):
        assert "FLOWLLM_TOKEN" not in os.environ
        print("@flow: ordinary log text", flush=True)
        os.write(1, b"native output without a newline")
        for i in range(args.steps):
            ctx.check_cancelled()
            ctx.report(step=i)
            await asyncio.sleep(0.1)
        return {"done": True}


class Submit(Request):
    request_key: str


class SubmitCounter(BaseStep):
    input_model = Submit
    daemon_client = Ref(DaemonClient)

    async def execute(self):
        ctx = self.context
        ctx.response.answer = await self.daemon_client.submit(
            "counter", {"steps": 30}, ctx.request.request_key, caller=ctx.caller
        )


class Greeting(Request):
    name: str = Field(min_length=1)


class Greet(BaseStep):
    input_model = Greeting

    async def execute(self):
        self.context.response.answer = f"Hello, {self.context.request.name}!"


def register(registry):
    registry.register("step", "greet", Greet)
    registry.register("step", "submit_counter", SubmitCounter)
    registry.register("task", "counter", Counter)


class Sample(Application):
    spec = AppSpec("sample", "1.0", register=register)
