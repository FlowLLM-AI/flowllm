import csv
import subprocess

from .metrics import metric, mib_to_bytes

tool = "nvidia-smi"


def collect():
    keys = "index,name,utilization.gpu,memory.total,memory.used,temperature.gpu"
    result = subprocess.run(
        [tool, "--query-gpu=" + keys, "--format=csv,noheader,nounits"],
        capture_output=True,
        text=True,
        check=True,
        timeout=3,
    )
    # Parse one physical line at a time so an unmatched quote cannot consume the next GPU.
    for line in result.stdout.splitlines():
        try:
            index, name, usage, total, used, temp = next(
                csv.reader([line], skipinitialspace=True, strict=True)
            )
            device = {
                "vendor": "nvidia",
                "index": int(index),
                "name": name,
                "usage_percent": metric(usage),
                "total_bytes": mib_to_bytes(total),
                "used_bytes": mib_to_bytes(used),
                "temperature": metric(temp),
            }
        except (csv.Error, ValueError):
            device = None
        yield device
