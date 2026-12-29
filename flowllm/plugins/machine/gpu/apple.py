"""Apple Silicon shares system memory. Never add it to dedicated VRAM totals."""

import plistlib
import subprocess

from .metrics import metric


def collect():
    result = subprocess.run(
        ["/usr/sbin/ioreg", "-r", "-c", "IOAccelerator", "-d", "1", "-a"],
        capture_output=True,
        timeout=3,
        check=True,
    )
    devices = []
    failed = False
    index = -1
    for card in plistlib.loads(result.stdout):
        if not isinstance(card, dict) or not isinstance(card.get("IOClass", ""), str):
            failed = True
            continue
        if not card.get("IOClass", "").startswith("AGX"):
            continue
        index += 1
        stats = card.get("PerformanceStatistics", {})
        if not isinstance(stats, dict):
            failed = True
            continue
        name = card.get("model")
        if isinstance(name, bytes):
            name = name.rstrip(b"\0").decode(errors="replace")
        devices.append(
            {
                "vendor": "apple",
                "name": name,
                "index": index,
                "usage_percent": metric(stats.get("Device Utilization %")),
                "shared_memory_used_bytes": metric(stats.get("In use system memory")),
                "used_bytes": None,
                "total_bytes": None,
            }
        )
    if failed:
        return ("partial" if devices else "unavailable"), devices or None, "probe_failed"
    if not devices:
        return "unsupported", None, "apple_gpu_probe_unavailable"
    if any(device["usage_percent"] is None for device in devices):
        return "partial", devices, "utilization_unavailable"
    return "ok", devices, None
