"""FlowLLM application and defaults."""

import reme_app

from .._version import __version__


class FlowLLMApp(reme_app.Application):
    """Declare an app_name and optionally a packaged defaults file."""

    app_name = "flowllm"
    version = __version__
    logo = "FlowLLM"
    defaults: str | None = "flowllm:builtin/config/default.yaml"

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        # A named application owns its plugin selection and CLI identity.
        declared = vars(cls)
        if "app_name" in declared:
            cls.defaults = declared.get("defaults")
            cls.logo = declared.get("logo", cls.app_name)
