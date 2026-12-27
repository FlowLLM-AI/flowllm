"""A bilingual greeting application built with FlowLLM."""

from flowllm import Application

from . import greetings
from ._version import __version__

__all__ = ["FlowDemo", "__version__", "main"]


class FlowDemo(Application):
    app_name = "flowdemo"
    version = __version__
    defaults = "flowdemo:default.yaml"
    web_assets = "flowdemo:static"
    backends = (greetings,)


def main():
    FlowDemo.cli()
