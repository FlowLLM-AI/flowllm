"""A bilingual greeting application built with FlowLLM."""

from flowllm import Application, AppSpec, run_cli

from ._version import __version__
from .greetings import Greeter, GreetStep, LanguagesStep

__all__ = ["FlowDemo", "__version__", "main"]


def register(registry):
    registry.register("greeter", "local", Greeter)
    registry.register("step", "greet_step", GreetStep)
    registry.register("step", "languages_step", LanguagesStep)


class FlowDemo(Application):
    spec = AppSpec("flowdemo", __version__, "flowdemo:default.yaml", register)


def main():
    run_cli(FlowDemo)
