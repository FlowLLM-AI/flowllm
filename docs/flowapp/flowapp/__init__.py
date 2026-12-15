"""One greeting job for CLI, MCP, Python and HTTP."""

from flowllm import Application, AppSpec, BaseStep, run_cli

from ._version import __version__

__all__ = ["FlowApp", "__version__", "main"]


class DemoStep(BaseStep):
    async def execute(self):
        name = self.context.arguments.get("name", "flowllm")
        self.context.response.answer = f"Hello, {name}!"


def register(registry):
    registry.register("step", "demo_step", DemoStep)


class FlowApp(Application):
    spec = AppSpec(
        "flowapp",
        __version__,
        "flowapp:default.yaml",
        register,
        skill_locales={"zh": "flowapp:skill/zh.yaml"},
    )


def main():
    run_cli(FlowApp)
