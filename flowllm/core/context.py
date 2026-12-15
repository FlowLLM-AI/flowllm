import asyncio
from dataclasses import dataclass, field
from types import MappingProxyType
from typing import TYPE_CHECKING

from ..schema import Response, StreamChunk
from .scope import Caller

if TYPE_CHECKING:
    from .application import Application


@dataclass
class RuntimeContext:
    app: "Application"
    caller: Caller
    request: object
    arguments: MappingProxyType
    response: Response
    execution: dict
    values: dict = field(default_factory=dict)
    cancelled: asyncio.Event = field(default_factory=asyncio.Event)
    queue: asyncio.Queue | None = None

    @property
    def logger(self):
        return self.app.logger

    async def emit(self, value):
        if self.queue is None:
            raise RuntimeError("emit requires a stream job")
        await self.queue.put(StreamChunk(data=value))
