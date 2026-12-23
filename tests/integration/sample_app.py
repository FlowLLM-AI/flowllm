import asyncio
import os
import sys

from flowllm import Application, AppSpec, BaseComponent, BaseStep, BaseTask, Request, Settings, register

__all__ = ["Counter", "Probe", "ReadSetting", "SubmitCounter"]


class SampleSettings(Settings):
    check_resources: bool = False


@register("probe")
class Probe(BaseComponent):
    component_type = "probe"
    marker = None

    async def _close(self):
        if self.marker is not None:
            self.marker.write_text("closed")


class Count(Request):
    steps: int = 300


@register("counter")
class Counter(BaseTask):
    env = ("SAMPLE_DATA_TOKEN",)
    direct = True
    retryable = True
    input_model = Count

    async def run(self, ctx, args):
        assert "FLOWLLM_TOKEN" not in os.environ
        assert "FLOWLLM_WEB_PASSWORD" not in os.environ
        assert ctx.task_dir.name == ctx.task_id
        if ctx.settings.check_resources:
            assert os.environ.get("SAMPLE_DATA_TOKEN") == "data-only"
            assert "SAMPLE_OTHER_TOKEN" not in os.environ
            probe = await ctx.component("probe")
            assert probe is await ctx.component("probe")
            probe.marker = ctx.task_dir / "marker"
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

    async def execute(self, ctx):
        ctx.response.answer = await ctx.tasks.submit(
            "counter", args={"steps": 30}, request_key=ctx.request.request_key
        )


@register("read_setting")
class ReadSetting(BaseStep):
    async def execute(self, ctx):
        ctx.response.answer = os.environ.get("SAMPLE_SETTING", "missing")


class Sample(Application):
    spec = AppSpec("sample", "1.0", settings_model=SampleSettings)
    modules = (sys.modules[__name__],)
