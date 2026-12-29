"""Read operating system counters and GPU metrics on the local host."""

import platform
from time import monotonic, time

from flowllm import register

from ...schema import ProbeResult, Section
from .base import BaseMachine


@register("local")
class LocalMachine(BaseMachine):
    default_backend = "local"

    def _init(self) -> None:
        super()._init()
        self._previous = {}

    async def _close(self) -> None:
        await super()._close()
        self._previous.clear()

    def read(self, key: Section) -> ProbeResult:
        if key == "gpu":
            from .gpu import collect

            return collect()
        if key in ("disk", "network"):
            return self._read_io(key)

        import psutil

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
                "uptime_seconds": time() - psutil.boot_time(),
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
            raise ValueError(f"unknown section: {key}")
        return "ok", data, None

    def _read_io(self, key):
        """Keep disk capacity available even when the OS hides I/O counters."""
        import psutil

        data = {}
        if key == "disk":
            path = self.paths.workspace
            while not path.exists() and path != path.parent:
                path = path.parent
            disk = psutil.disk_usage(str(path))
            data = {"total_bytes": disk.total, "available_bytes": disk.free}
            probe, fields = psutil.disk_io_counters, ("read_bytes", "write_bytes")
        else:
            probe, fields = psutil.net_io_counters, ("bytes_sent", "bytes_recv")

        try:
            # Keep the baseline per instance and let a counter reset invalidate the rate.
            counter = probe(nowrap=False)
        except (OSError, psutil.Error):
            counter = None
        if counter is None:
            self._previous.pop(key, None)
            return ("partial" if data else "unavailable"), data or None, "counters_unavailable"
        data.update(self._rates(key, counter, fields))
        return "ok", data, None

    def _rates(self, key, counter, fields):
        now = monotonic()
        previous, start = self._previous.get(key, (None, now))
        self._previous[key] = counter, now
        rates = {}
        for field in fields:
            delta = getattr(counter, field) - getattr(previous, field) if previous else -1
            rates[field + "_per_second"] = (
                round(delta / (now - start)) if delta >= 0 and now > start else None
            )
        return rates
