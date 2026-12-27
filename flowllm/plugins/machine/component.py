"""Collect and cache each independent host probe for five seconds."""

import asyncio
import platform
import time
from copy import deepcopy
from datetime import UTC, datetime
from typing import Literal, get_args

from reme.app import BaseComponent, register

Section = Literal["system", "cpu", "memory", "swap", "gpu", "disk", "network"]


@register("local")
class Machine(BaseComponent):
    component_type = "machine"

    def __init__(self, **params):
        super().__init__(**params)
        self.previous = {}
        self.cache = {}
        self.pending: dict[Section, asyncio.Task] = {}

    def read(self, key: Section):
        import psutil

        if key == "gpu":
            from .gpu import collect

            return collect()
        data: dict[str, object]
        if key == "cpu":
            data = {
                "model": platform.processor(),
                "logical": psutil.cpu_count(),
                "physical": psutil.cpu_count(logical=False),
                "usage_percent": psutil.cpu_percent(0.1),
            }
        elif key == "system":
            data = {
                "os": platform.system(),
                "architecture": platform.machine(),
                "uptime_seconds": time.time() - psutil.boot_time(),
            }
        elif key in ("memory", "swap"):
            stats = psutil.virtual_memory() if key == "memory" else psutil.swap_memory()
            data = {
                "total_bytes": stats.total,
                "used_bytes": stats.used,
                "usage_percent": stats.percent,
                "available_bytes": getattr(stats, "available", stats.free),
            }
        else:
            data = {}
            if key == "disk":
                if self.app is None:
                    raise RuntimeError("disk probe requires an application workspace")
                path = self.app.paths.workspace
                while not path.exists() and path != path.parent:
                    path = path.parent
                disk = psutil.disk_usage(str(path))
                data = {"total_bytes": disk.total, "available_bytes": disk.free}
                probe, fields = psutil.disk_io_counters, ("read_bytes", "write_bytes")
            else:
                probe, fields = psutil.net_io_counters, ("bytes_sent", "bytes_recv")
            try:
                counter = probe()
            except (OSError, psutil.Error):
                counter = None
            if counter is None:
                self.previous.pop(key, None)
                return ("partial" if data else "unavailable"), data or None, "counters_unavailable"
            data.update(self._rates(key, counter, fields))
        return "ok", data, None

    def _rates(self, key, counter, fields):
        now = time.monotonic()
        previous, start = self.previous.get(key, (None, now))
        self.previous[key] = counter, now
        rates = {}
        for field in fields:
            delta = getattr(counter, field) - getattr(previous, field) if previous else -1
            rates[field + "_per_second"] = (
                round(delta / (now - start)) if delta >= 0 and now > start else None
            )
        return rates

    async def _sample(self, key: Section):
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
        self.cache[key] = (time.monotonic(), item)
        return item

    async def _section(self, key: Section):
        saved, item = self.cache.get(key, (0, None))
        if item and time.monotonic() - saved < 5:
            return item
        # Cancelling a caller cannot stop its thread. Keep sharing the probe until it finishes.
        if key not in self.pending:
            task = self.pending[key] = asyncio.create_task(self._sample(key))
            task.add_done_callback(lambda _: self.pending.pop(key))
        return await asyncio.shield(self.pending[key])

    async def _close(self):
        await asyncio.gather(*self.pending.values())

    async def status(self, sections: list[Section] | None = None):
        keys = get_args(Section) if sections is None else sections
        values = await asyncio.gather(*(self._section(key) for key in keys))
        states = {value["status"] for value in values}
        return {
            "sampled_at": datetime.now(UTC).isoformat(),
            "sections": dict(zip(keys, deepcopy(values), strict=True)),
            "status": next(iter(states)) if len(states) == 1 else "partial",
        }
