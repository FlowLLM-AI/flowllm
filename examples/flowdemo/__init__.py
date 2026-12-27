"""Let other applications use News without importing the greeting application."""

from typing import TYPE_CHECKING

from ._version import __version__

__all__ = ["FlowDemo", "__version__"]

if TYPE_CHECKING:
    from .core.application import FlowDemo
else:

    def __getattr__(name: str):
        if name == "FlowDemo":
            from .core.application import FlowDemo

            return FlowDemo
        raise AttributeError(name)
