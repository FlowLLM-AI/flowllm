"""A bilingual greeting application built with FlowLLM."""

from flowllm import Application

from .._version import __version__
from .components import greeter
from .steps import greetings


class FlowDemo(Application):
    app_name = "flowdemo"
    version = __version__
    logo = "FlowDemo"
    defaults = "flowdemo:builtin/config/default.yaml"
    web_assets = "flowdemo:static"
    backends = (greeter, greetings)
