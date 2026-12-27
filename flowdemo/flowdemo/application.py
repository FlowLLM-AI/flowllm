"""A bilingual greeting application built with reme.app."""

from reme.app import Application

from . import greetings
from ._version import __version__


class FlowDemo(Application):
    app_name = "flowdemo"
    version = __version__
    logo = "FlowDemo"
    defaults = "flowdemo:default.yaml"
    web_assets = "flowdemo:static"
    backends = (greetings,)
