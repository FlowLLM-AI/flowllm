"""Reference application for the reme.app framework."""

from reme.app import Application

from .._version import __version__


class FlowLLM(Application):
    app_name = "flowllm"
    version = __version__
    logo = "FlowLLM"
    defaults = "flowllm.builtin.config:default.yaml"
