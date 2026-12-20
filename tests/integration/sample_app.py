import asyncio
import os
import sys

from flowllm import Application, AppSpec, BaseStep, BaseTask, Ref, Request, register
from flowllm.components import DaemonClient

__all__ = ["Counter", "ReadSetting", "SubmitCounter"]


class Count(Request):
    steps: int = 300


@register("counter")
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


@register("submit_counter")
class SubmitCounter(BaseStep):
    input_model = Submit
    daemon_client = Ref(DaemonClient)

    async def execute(self):
        ctx = self.context
        ctx.response.answer = await self.daemon_client.submit(
            "counter", {"steps": 30}, ctx.request.request_key, caller=ctx.caller
        )


@register("read_setting")
class ReadSetting(BaseStep):
    async def execute(self):
        self.context.response.answer = os.environ.get("SAMPLE_SETTING", "missing")


class Sample(Application):
    spec = AppSpec("sample", "1.0")
    modules = (sys.modules[__name__],)
