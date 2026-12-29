import json
import subprocess

from .metrics import device_name, metric

tool = "rocm-smi"


def collect():
    output = subprocess.run(
        [tool, "--showproductname", "--showuse", "--showmeminfo", "vram", "--json"],
        capture_output=True,
        text=True,
        check=True,
        timeout=3,
    )
    for card, row in json.loads(output.stdout).items():
        if not card.startswith("card"):
            continue
        if not card[4:].isdecimal() or not isinstance(row, dict):
            yield None
            continue
        try:
            device = {
                "vendor": "amd",
                "index": int(card[4:]),
                "name": device_name(row.get("Card series")),
                "usage_percent": metric(row.get("GPU use (%)")),
                "total_bytes": metric(row.get("VRAM Total Memory (B)")),
                "used_bytes": metric(row.get("VRAM Total Used Memory (B)")),
            }
        except ValueError:
            device = None
        yield device
