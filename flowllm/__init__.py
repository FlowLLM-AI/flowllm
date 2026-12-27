"""FlowLLM application and plugin API."""

from typing import TYPE_CHECKING

from ._version import __version__
from .app import (
    Application as BaseApplication,
)
from .app import (
    BaseComponent,
    BaseJob,
    BaseStep,
    BaseTask,
    FlowError,
    Ref,
    Request,
    Response,
    RuntimeContext,
    RuntimePlan,
    Settings,
    StreamChunk,
    TaskContext,
    register,
)

if TYPE_CHECKING:
    from .app.services.http import HttpService


class Application(BaseApplication):
    env_prefix = "FLOWLLM"
    plugin_group = "flowllm.plugins"


class FlowLLM(Application):
    app_name = "flowllm"
    version = __version__
    logo = "FlowLLM"


def __getattr__(name):
    if name == "HttpService":
        from .app.services.http import HttpService

        return HttpService
    raise AttributeError(name)


__all__ = [
    "Application",
    "BaseComponent",
    "BaseJob",
    "BaseStep",
    "BaseTask",
    "FlowError",
    "FlowLLM",
    "HttpService",
    "Ref",
    "Request",
    "Response",
    "RuntimeContext",
    "RuntimePlan",
    "Settings",
    "StreamChunk",
    "TaskContext",
    "__version__",
    "register",
]
