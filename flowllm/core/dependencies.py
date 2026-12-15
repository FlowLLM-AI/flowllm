from dataclasses import dataclass
from functools import lru_cache
from typing import TYPE_CHECKING, Generic, TypeVar, overload

if TYPE_CHECKING:
    from .component import BaseComponent

T = TypeVar("T", bound="BaseComponent")


@dataclass(frozen=True)
class Dependency:
    name: str | None
    base_cls: type
    optional: bool = False


class Ref(Generic[T]):
    def __init__(self, base_cls: type[T], kind=None, *, optional=False):
        self.base_cls = base_cls
        self.kind = kind or base_cls.component_type
        self.optional = optional

    if TYPE_CHECKING:
        # BaseStep.prepare injects an instance, leaving the class marker intact.
        @overload
        def __get__(self, instance: None, owner: type) -> "Ref[T]": ...

        @overload
        def __get__(self, instance: object, owner: type) -> T: ...

        def __get__(self, instance, owner) -> "Ref[T] | T": ...


@lru_cache(maxsize=512)
def refs(cls):
    attributes = {k: v for base in reversed(cls.__mro__) for k, v in vars(base).items()}
    return {k: v for k, v in attributes.items() if isinstance(v, Ref)}
