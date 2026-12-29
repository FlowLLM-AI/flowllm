"""Public application base and the bundled FlowLLM CLI."""

from reme_app import Application as BaseApplication

from .._version import __version__


class Application(BaseApplication):
    """Subclass with an app_name to isolate credentials, plugins and workspace."""

    app_name = "flowllm"
    version = __version__


class FlowLLM(Application):
    """Default command-line application with host metrics enabled."""

    logo = "FlowLLM"
    defaults = "flowllm:builtin/config/default.yaml"
