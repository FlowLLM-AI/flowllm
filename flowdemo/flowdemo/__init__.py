"""A bilingual greeting application built with FlowLLM."""

from flowllm import Application, AppSpec, run_cli

from . import greetings
from ._version import __version__

__all__ = ["FlowDemo", "__version__", "main"]


class FlowDemo(Application):
    spec = AppSpec("flowdemo", __version__, "flowdemo:default.yaml", web_assets="flowdemo:static")
    modules = (greetings,)


def main():
    run_cli(FlowDemo)
