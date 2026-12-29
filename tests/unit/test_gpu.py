"""GPU providers use simulated device output on every platform."""

import json
import plistlib
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from flowllm import FlowLLMApp
from flowllm.plugins.machine.components.machine import gpu


@pytest.fixture
def tools(monkeypatch):
    outputs = {}

    def run(command, **kwargs):
        output = outputs[command[0]]
        if isinstance(output, Exception):
            raise output
        return SimpleNamespace(stdout=output)

    monkeypatch.setattr("platform.system", lambda: "Linux")
    monkeypatch.setattr("shutil.which", lambda name: name if name in outputs else None)
    monkeypatch.setattr("subprocess.run", run)
    return outputs


@pytest.mark.parametrize("failed", [False, True])
def test_multiple_providers(tools, failed):
    tools["rocm-smi"] = OSError() if failed else '{"card0": {"GPU use (%)": "4"}}'
    tools["nvidia-smi"] = "0, Test, 80, 2, 1, N/A"
    status, devices, _ = gpu.collect()
    assert status == ("partial" if failed else "ok")
    assert devices
    assert devices[-1]["used_bytes"] == 2**20
    assert devices[-1]["temperature"] is None
    if not failed:
        assert devices[0]["usage_percent"] == 4


@pytest.mark.parametrize(
    ("tool", "output", "expected"),
    [
        ("nvidia-smi", '0, "GPU, A", 33, 2, 1, 45\n1, broken\n2, GPU, 44, 3, 1, 40', [0, 2]),
        ("nvidia-smi", '0, "unfinished\n1, GPU, 44, 3, 1, 40', [1]),
        ("nvidia-smi", "bad, GPU, 66, 3, 1, 40", []),
        ("rocm-smi", '{"card0": {}, "card1": null, "card2": {}, "system": {}}', [0, 2]),
        ("rocm-smi", '{"cardX": {}, "card1": {}}', [1]),
        ("rocm-smi", '{"card0": null}', []),
    ],
)
def test_malformed_cards_do_not_hide_valid_devices(tools, tool, output, expected):
    tools[tool] = output
    status, devices, reason = gpu.collect()
    assert status == ("partial" if expected else "unavailable")
    assert reason == "probe_failed"
    assert [device["index"] for device in devices or []] == expected
    if not expected:
        assert devices is None


def test_no_devices_is_distinct_from_a_missing_tool(tools):
    assert gpu.collect() == ("unavailable", None, "missing_probe")
    tools["nvidia-smi"] = ""
    assert gpu.collect() == ("unsupported", None, "no_devices")


def apple_cards(*statistics, model: object = b"Apple\0"):
    cards = [
        {"IOClass": "AGXAccelerator", "model": model, "PerformanceStatistics": stats} for stats in statistics
    ]
    with patch("platform.system", return_value="Darwin"), patch("subprocess.run") as run:
        run.return_value.stdout = plistlib.dumps(cards)
        return gpu.collect()


def test_apple_shared_memory_and_missing_metrics():
    status, devices, _ = apple_cards({"Device Utilization %": 25, "In use system memory": 1234})
    assert status == "ok"
    assert devices
    assert devices[0]["name"] == "Apple"
    assert devices[0]["usage_percent"] == 25
    assert devices[0]["shared_memory_used_bytes"] == 1234
    assert devices[0]["total_bytes"] is None
    status, devices, reason = apple_cards(
        {"Device Utilization %": float("nan"), "In use system memory": float("inf")}, model=[b"bad"]
    )
    assert (status, reason) == ("partial", "utilization_unavailable")
    assert devices
    assert devices[0]["name"] is None
    assert devices[0]["usage_percent"] is None
    assert devices[0]["shared_memory_used_bytes"] is None


def test_apple_bad_cards_preserve_indices():
    good = {"Device Utilization %": 25}
    status, devices, reason = apple_cards(good, "bad", good)
    assert (status, reason) == ("partial", "probe_failed")
    assert devices
    assert [device["index"] for device in devices] == [0, 2]
    assert apple_cards("bad") == ("unavailable", None, "probe_failed")


async def test_nonfinite_metrics_are_null_in_sdk_and_json(tmp_path, tools):
    tools["rocm-smi"] = (
        '{"card0": {"Card series": NaN, "GPU use (%)": "NaN", "VRAM Total Memory (B)": "Infinity", '
        '"VRAM Total Used Memory (B)": "42"}, "card1": {"Card series": "\\ud800"}}'
    )
    tools["nvidia-smi"] = "0, Test, 65, inf, 1.5, -inf\n1, Test, NaN, 1e308, N/A, 37"
    async with FlowLLMApp(launch=tmp_path) as app:
        result = await app.call("machine_status", sections=["gpu"])
    section = result.answer["sections"]["gpu"]
    assert result.success
    assert section["status"] == "ok"
    amd, invalid, first, second = section["data"]
    assert amd["name"] is invalid["name"] is None
    assert (amd["usage_percent"], amd["total_bytes"], amd["used_bytes"]) == (None, None, 42)
    assert (first["usage_percent"], first["total_bytes"], first["used_bytes"]) == (65, None, 1536 * 1024)
    assert first["temperature"] is None
    assert (second["usage_percent"], second["total_bytes"], second["temperature"]) == (None, None, 37)
    raw = json.dumps(result.answer, allow_nan=False, ensure_ascii=False).encode()
    assert json.loads(raw) == result.model_dump(mode="json")["answer"]
