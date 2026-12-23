from functools import lru_cache
from typing import TYPE_CHECKING, Generic, TypeVar, overload

from pydantic import ValidationError

if TYPE_CHECKING:
    from ..components.base import BaseComponent

T = TypeVar("T", bound="BaseComponent")


class Ref(Generic[T]):
    def __init__(self, base_cls: type[T], kind=None, *, optional=False):
        self.base_cls = base_cls
        self.kind = kind or base_cls.component_type
        self.optional = optional

    if TYPE_CHECKING:
        # The runtime injects an instance, leaving the class marker intact.
        @overload
        def __get__(self, instance: None, owner: type) -> "Ref[T]": ...

        @overload
        def __get__(self, instance: object, owner: type) -> T: ...

        def __get__(self, instance, owner) -> "Ref[T] | T": ...


@lru_cache(maxsize=512)
def refs(cls):
    attributes = {k: v for base in reversed(cls.__mro__) for k, v in vars(base).items()}
    return {k: v for k, v in attributes.items() if isinstance(v, Ref)}


def validate_binding(cls, binding, path):
    unknown = binding.refs.keys() - refs(cls).keys()
    if unknown:
        raise ValueError(f"{path}.refs: unknown reference {sorted(unknown)}")
    try:
        return cls.settings_model.model_validate(binding.settings)
    except ValidationError as exc:
        err = exc.errors()[0]
        field = ".".join(map(str, err["loc"]))
        raise ValueError(f"{path}.settings.{field}: {err['type']}") from None


def validate_graph(config, registry, borrowed):
    """Validate the complete dependency graph without constructing components."""
    checked = {}

    def resolve(key, stack):
        if key in checked:
            return checked[key]
        kind, name = key
        if key in stack:
            raise ValueError(f"component cycle {[*stack, key]}")
        if name in borrowed.get(kind, {}):
            return type(borrowed[kind][name])
        binding = config.components.get(kind, {}).get(name)
        if not binding:
            return None
        cls = registry.get(kind, binding.backend)
        path = f"components.{kind}.{name}"
        validate_binding(cls, binding, path)
        check_refs(cls, binding, path, (*stack, key))
        checked[key] = cls
        return cls

    def check_refs(cls, binding, path, stack):
        for attr, ref in refs(cls).items():
            name = binding.refs.get(attr)
            if name is None and ref.optional:
                continue
            target = resolve((ref.kind, name), stack)
            if target is None or not issubclass(target, ref.base_cls):
                raise ValueError(f"{path}.refs.{attr}: expected {ref.base_cls.__name__} at {ref.kind}.{name}")

    for kind, configs in config.components.items():
        for name in configs:
            resolve((kind, name), ())
    for name, job in config.jobs.items():
        for i, entry in enumerate(job.steps):
            check_refs(registry.get("step", entry.backend), entry, f"jobs.{name}.steps.{i}", ())
