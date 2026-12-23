import asyncio
from typing import TYPE_CHECKING, Any

from ..schema import Settings

if TYPE_CHECKING:
    from ..core.application import Application
    from ..task import TaskContext


class BaseComponent:
    component_type = "component"

    settings_model: type[Settings] = Settings
    settings: Any

    def __init__(self, *, name="default", backend="", settings=None):
        self.name = name
        self.backend = backend
        self.settings = self.settings_model.model_validate({} if settings is None else settings)
        self.app: Application | TaskContext | None = None
        self.is_started = False
        self._lock = asyncio.Lock()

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
