"""Shared sampling, caching and lifecycle for machine backends."""

import asyncio
from abc import ABC, abstractmethod
from copy import deepcopy
from datetime import UTC, datetime
from time import monotonic

from flowllm import BaseComponent

from ...schema import MachineStatusRequest, ProbeResult, Section


class BaseMachine(BaseComponent, ABC):
    component_type = "machine"

    def _init(self) -> None:
        self._cache: dict[Section, tuple[float, dict]] = {}
        self._pending: dict[Section, asyncio.Task] = {}

    @abstractmethod
    def read(self, key: Section) -> ProbeResult:
        """Read one section in a worker thread and return its status, data and reason."""

    async def _sample(self, key: Section) -> dict:
        saved, item = self._cache.get(key, (0, None))
        if item is not None and monotonic() - saved < 5:
            return item
        try:
            status, data, reason = await asyncio.to_thread(self.read, key)
        except Exception:
            # A missing or broken probe must not suppress the other sections.
            status, data, reason = "unavailable", None, "probe_failed"
        item = {
            "status": status,
            "data": data,
            "reason": reason,
            "sampled_at": datetime.now(UTC).isoformat(),
        }
        self._cache[key] = (monotonic(), item)
        return item

    def _section(self, key: Section) -> asyncio.Future:
        # Register the probe before collect yields so close cannot miss a submitted read.
        if key not in self._pending:
            task = asyncio.create_task(self._sample(key))
            self._pending[key] = task
            task.add_done_callback(lambda _: self._pending.pop(key))
        return asyncio.shield(self._pending[key])

    async def _close(self) -> None:
        while self._pending:
            await asyncio.wait(self._pending.values())
        self._cache.clear()

    async def status(self, sections: list[Section] | None = None):
        """Validate standalone calls with the same model as the job."""
        return await self.collect(MachineStatusRequest(sections=sections))

    async def collect(self, request: MachineStatusRequest):
        keys = request.selected_sections
        values = await asyncio.gather(*(self._section(key) for key in keys))
        states = {value["status"] for value in values}
        return {
            "sampled_at": datetime.now(UTC).isoformat(),
            "sections": dict(zip(keys, deepcopy(values), strict=True)),
            "status": next(iter(states)) if len(states) == 1 else "partial",
        }
