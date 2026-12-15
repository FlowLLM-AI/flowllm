import asyncio
from typing import TYPE_CHECKING, Literal, TypeVar, overload

from .dependencies import Dependency

if TYPE_CHECKING:
    from ..task import TaskContext
    from .application import Application

T = TypeVar("T")


class BaseComponent:
    component_type = "component"

    def __init__(self, *, name="default", backend="", **settings):
        self.name = name
        self.backend = backend
        self.settings = settings
        self.app: Application | TaskContext | None = None
        self.is_started = False
        self._lock = asyncio.Lock()

    @staticmethod
    @overload
    def bind(name, base_cls: type[T], *, optional: Literal[False] = False) -> T: ...

    @staticmethod
    @overload
    def bind(name, base_cls: type[T], *, optional: bool) -> T | None: ...

    @staticmethod
    def bind(name, base_cls: type[T], *, optional=False) -> Dependency | T | None:
        # ComponentGraph replaces this marker with the declared instance before startup.
        return Dependency(name, base_cls, optional)

    async def start(self):
        async with self._lock:
            if not self.is_started:
                try:
                    await self._start()
                except BaseException:
                    await self._close()
                    raise
                self.is_started = True

    async def close(self):
        async with self._lock:
            if self.is_started:
                try:
                    await self._close()
                finally:
                    self.is_started = False

    async def _start(self):
        pass

    async def _close(self):
        pass

    async def health(self):
        return {"status": "healthy" if self.is_started else "closed"}

    async def stats(self):
        return {"status": "unsupported"}
