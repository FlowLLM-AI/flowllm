"""Built-in backend modules and packaged presets."""

from types import ModuleType

__all__ = ["modules"]


def modules() -> tuple[ModuleType, ...]:
    """Load backend definitions only when assembling an application."""
    from .. import components, jobs
    from ..steps import management, system

    return components, jobs, system, management
