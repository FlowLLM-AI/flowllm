"""Declare backend names on classes and collect exports for one application."""

from collections.abc import Callable, Mapping
from types import MappingProxyType, ModuleType
from typing import TypeVar

from ..schema.config import valid_component_type

T = TypeVar("T", bound=type)
_NAMES = "__flowllm_names__"


def register(name: str, *aliases: str) -> Callable[[T], T]:
    """Mark a class for discovery through an application module's __all__."""
    names = (name, *aliases)
    if any(not isinstance(key, str) or not key.strip() for key in names):
        raise ValueError("backend names must be non-empty strings")
    if len(set(names)) != len(names):
        raise ValueError(f"duplicate backend names: {names}")

    def decorate(cls: T) -> T:
        if not isinstance(cls, type):
            raise TypeError("@register requires a class")
        if _NAMES in vars(cls):
            raise ValueError(f"{cls.__qualname__} already has a registration")
        setattr(cls, _NAMES, names)
        return cls

    return decorate


def _kind(cls: type) -> str:
    # These base classes can themselves import the decorator.
    from ..components.base import BaseComponent
    from ..jobs import BaseJob
    from ..steps import BaseStep
    from ..task import BaseTask

    if isinstance(cls, type):
        for base, kind in ((BaseStep, "step"), (BaseJob, "job"), (BaseTask, "task")):
            if issubclass(cls, base):
                return kind
        if issubclass(cls, BaseComponent):
            kind = cls.component_type
            if isinstance(kind, str) and valid_component_type(kind):
                return kind
            raise TypeError(f"invalid component_type {kind!r} on {cls.__qualname__}")
    raise TypeError(f"{cls!r} must be a FlowLLM component, step, job or task")


class Registry:
    """An application owns its backend table. Imports never mutate it."""

    def __init__(self, *modules: ModuleType):
        self._groups = {}
        for module in modules:
            if not isinstance(module, ModuleType):
                raise TypeError("Application.modules must contain Python modules")
            exports = getattr(module, "__all__", None)
            if not isinstance(exports, (list, tuple)):
                raise ValueError(f"{module.__name__} must declare __all__ as a list or tuple")
            for export in exports:
                try:
                    cls = getattr(module, export)
                except AttributeError:
                    raise ValueError(f"{module.__name__}.__all__ exports missing name {export!r}") from None
                if isinstance(cls, type):
                    # A subclass must opt in even when its parent is registered.
                    for name in vars(cls).get(_NAMES, ()):
                        self.add(name, cls)

    def add(self, name: str, cls: type, *, kind: str | None = None) -> None:
        if isinstance(self._groups, MappingProxyType):
            raise RuntimeError("registry frozen")
        actual = _kind(cls)
        if kind is not None and kind != actual:
            raise TypeError(f"{kind}:{name} requires {kind}, got {actual}")
        if not isinstance(name, str) or not name.strip():
            raise ValueError("backend name must be a non-empty string")
        group = self._groups.setdefault(actual, {})
        if name in group:
            previous = group[name]
            raise ValueError(
                f"duplicate {actual}:{name} from {previous.__module__}.{previous.__qualname__} "
                f"and {cls.__module__}.{cls.__qualname__}"
            )
        group[name] = cls

    def get(self, kind: str, name: str) -> type:
        try:
            return self._groups[kind][name]
        except KeyError:
            raise ValueError(f"unknown backend {kind}:{name}") from None

    def backends(self, kind: str) -> Mapping[str, type]:
        return MappingProxyType(self._groups.get(kind, {}))

    def freeze(self) -> None:
        self._groups = MappingProxyType({k: MappingProxyType(v) for k, v in self._groups.items()})
