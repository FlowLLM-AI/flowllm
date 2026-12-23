"""Built-in backend modules and packaged presets."""

from types import ModuleType

__all__ = ["modules"]


def modules() -> tuple[ModuleType, ...]:
    """Load backend definitions only when assembling an application."""
    from .. import jobs
    from ..components import client, daemon_client, machine
    from ..steps import management, system

    return client, daemon_client, machine, jobs, system, management
