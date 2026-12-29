"""Let other applications use News without importing the greeting application."""

from ._exports import __dir__ as __dir__
from ._exports import __getattr__ as __getattr__
from ._version import __version__

__all__ = ["FlowDemo", "__version__"]  # pyright: ignore[reportUnsupportedDunderAll]
