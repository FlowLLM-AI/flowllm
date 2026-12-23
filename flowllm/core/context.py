import asyncio
from dataclasses import dataclass, field
from types import MappingProxyType
from typing import TYPE_CHECKING

from ..schema import Response, StreamChunk
from .access.policy import Caller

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

    @property
    def settings(self):
        return self.app.settings

    @property
    def tasks(self):
        from ..task.client import TaskClient

        return TaskClient(self)

    async def emit(self, value):
        if self.queue is None:
            raise RuntimeError("emit requires a stream job")
        adapter = self.app.job_manager.jobs[self.execution["job"]].event
        if adapter:
            value = adapter.dump_python(adapter.validate_python(value), mode="json")
        await self.queue.put(StreamChunk(data=value))
