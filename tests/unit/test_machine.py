"""Host probes are opt-in at the service boundary and isolated per application."""

import asyncio
import json
import plistlib
import subprocess
import sys
import threading
from importlib.metadata import version
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from pydantic import ValidationError

from flowllm import Application, FlowLLM, __version__
from flowllm.plugins.machine.components import Machine
from flowllm.plugins.machine.gpu import apple, base


def test_no_business_imports(tmp_path):
    subprocess.run(
        [
            sys.executable,
            "-c",
            """
import sys
from flowllm import FlowLLM
from flowllm.core import FlowLLM as CoreApp
assert CoreApp is FlowLLM
assert not FlowLLM.plan({"plugins": []}).plugins.loaded
assert "flowllm.plugins.machine" not in sys.modules
assert "machine_status" not in FlowLLM.plan({"plugins": []}).config.jobs
assert set(FlowLLM.plan({}).plugins.loaded) == {"machine"}
assert "flowllm.plugins.machine.gpu" not in sys.modules
assert {"reme", "reme_engine"}.isdisjoint(sys.modules)
""",
        ],
        cwd=tmp_path,
        check=True,
    )


def test_application_base_is_independent_of_machine(tmp_path):
    class Orders(Application):
        app_name = "orders-api"

    for host, prefix in ((Application, "FLOWLLM"), (Orders, "ORDERS_API")):
        plan = host.plan({}, launch=tmp_path)
        assert not plan.plugins.loaded
        assert "machine_status" not in plan.config.jobs
        assert plan.config.service.token_env == f"{prefix}_TOKEN"
        assert host.plugin_group() == f"{prefix.lower()}.plugins"
        assert plan.paths.workspace == tmp_path / f".{host.app_name}"


async def test_application_identity_and_selection(tmp_path):
    async with FlowLLM(launch=tmp_path) as app:
        info = await app.call("version")
        assert info.answer == __version__ == version("flowllm")
        assert info.metadata["framework_version"] == version("reme-app")
        assert app.config.service.token_env == "FLOWLLM_TOKEN"
        assert app.paths.workspace == tmp_path / ".flowllm"
        assert not app.config.jobs["machine_status"].expose
        assert not app.config.schedules
        for sections in ([], ["cpu", "cpu"], ["unknown"]):
            assert not (await app.call("machine_status", sections=sections)).success
        with patch("flowllm.plugins.machine.gpu.collect", side_effect=OSError):
            result = await app.call("machine_status")
        assert result.success
        assert result.answer["status"] == "partial"
        sections = result.answer["sections"]
        assert set(sections) == {"system", "cpu", "memory", "swap", "gpu", "disk", "network"}
        assert sections["gpu"]["reason"] == "probe_failed"
        assert sections["system"]["status"] == "ok"


@pytest.mark.parametrize("sections", [[], ["cpu", "cpu"], ["system", "typo"]])
async def test_machine_validates_sections_before_sampling(sections):
    machine = Machine()
    with patch.object(machine, "read") as read:
        with pytest.raises(ValidationError):
            await machine.status(sections)
        read.assert_not_called()


@pytest.mark.parametrize("section", ["", "typo"])
def test_unknown_probe_never_reads_network(section):
    with patch("psutil.net_io_counters") as network:
        with pytest.raises(ValueError, match="unknown section"):
            Machine().read(section)
        network.assert_not_called()


async def test_cache_is_local_and_concurrent_calls_share_one_probe():
    machine = Machine()
    with patch.object(machine, "read", return_value=("ok", {"count": 1}, None)) as read:
        one, two = await asyncio.gather(machine.status(["cpu"]), machine.status(["cpu"]))
        read.assert_called_once_with("cpu")
        one["sections"]["cpu"]["data"]["count"] = 2
        assert two["sections"]["cpu"]["data"]["count"] == 1
        assert not Machine().cache
        saved, cached = machine.cache["cpu"]
        machine.cache["cpu"] = saved - 6, cached
        await machine.status(["cpu"])
        assert read.call_count == 2


async def test_restart_discards_cached_samples_and_rate_baselines(tmp_path):
    app = FlowLLM(launch=tmp_path)
    counters = [SimpleNamespace(bytes_sent=n, bytes_recv=n) for n in (10, 30)]
    with patch("psutil.net_io_counters", side_effect=counters) as probe:
        for run in (1, 2):
            async with app:
                for _ in range(2):
                    result = await app.call("machine_status", sections=["network"])
                    assert result.answer["status"] == "ok"
                    assert result.answer["sections"]["network"]["data"] == {
                        "bytes_sent_per_second": None,
                        "bytes_recv_per_second": None,
                    }
                assert probe.call_count == run


async def test_cancelled_request_leaves_the_shared_probe_running():
    machine = Machine()
    started = asyncio.Event()
    release = threading.Event()
    loop = asyncio.get_running_loop()

    def sample(key):
        loop.call_soon_threadsafe(started.set)
        release.wait(5)
        return "ok", {"section": key}, None

    with patch.object(machine, "read", side_effect=sample) as read:
        first = asyncio.create_task(machine.status(["cpu"]))
        try:
            await asyncio.wait_for(started.wait(), 5)
            first.cancel()
            with pytest.raises(asyncio.CancelledError):
                await first
        finally:
            release.set()
        assert (await machine.status(["cpu"]))["status"] == "ok"
        read.assert_called_once_with("cpu")


async def test_standalone_and_managed_machines_probe_their_own_disk(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    workspace = tmp_path / "consumer"
    workspace.mkdir()
    async with Machine() as machine:
        with (
            patch("psutil.disk_usage", return_value=SimpleNamespace(total=100, free=40)) as usage,
            patch("psutil.disk_io_counters", return_value=None),
        ):
            await machine.status(["disk"])
            usage.assert_called_once_with(str(tmp_path.resolve()))
            usage.reset_mock()
            async with FlowLLM(workspace={"root": str(workspace)}) as app:
                managed = await app.component("machine")
                assert managed is not machine
                result = await app.call("machine_status", sections=["disk"])
                assert result.answer["sections"]["disk"]["data"]["total_bytes"] == 100
                usage.assert_called_once_with(str(workspace.resolve()))
            assert not managed.is_started
        assert machine.app is None
        assert machine.is_started


async def test_missing_counters_keep_disk_capacity_and_report_the_gap(tmp_path):
    disk = SimpleNamespace(total=100, free=40)
    with (
        patch("psutil.disk_usage", return_value=disk),
        patch("psutil.disk_io_counters", return_value=None),
        patch("psutil.net_io_counters", return_value=None),
    ):
        async with FlowLLM(launch=tmp_path) as app:
            result = await app.call("machine_status", sections=["disk", "network"])
    sections = result.answer["sections"]
    assert sections["disk"]["status"] == "partial"
    assert sections["disk"]["data"] == {"total_bytes": 100, "available_bytes": 40}
    assert sections["network"]["status"] == "unavailable"
    assert sections["network"]["data"] is None
    assert {item["reason"] for item in sections.values()} == {"counters_unavailable"}


def test_rate_requires_a_previous_sample_and_ignores_counter_resets():
    machine = Machine()
    with patch("flowllm.plugins.machine.components.local.time.monotonic", side_effect=[10, 12, 13]):
        rates = [
            machine._rates("network", SimpleNamespace(bytes_sent=n), ("bytes_sent",))["bytes_sent_per_second"]
            for n in (2, 10, 1)
        ]
        assert rates == [None, 4, None]


@pytest.mark.parametrize("failed", [False, True])
def test_multiple_gpu_providers(monkeypatch, failed):
    monkeypatch.setattr(base.platform, "system", lambda: "Linux")
    monkeypatch.setattr(base.shutil, "which", lambda name: name)

    def probe(command, **kwargs):
        if command[0] == "rocm-smi":
            if failed:
                raise OSError
            return SimpleNamespace(stdout='{"card0": {"Card series": "AMD", "GPU use (%)": "4"}}')
        return SimpleNamespace(stdout="0, Test, 80, 2, 1, N/A")

    monkeypatch.setattr(subprocess, "run", probe)
    status, devices, _ = base.collect()
    assert status == ("partial" if failed else "ok")
    assert devices
    assert devices[-1]["used_bytes"] == 2**20
    assert devices[-1]["temperature"] is None
    if not failed:
        assert devices[0]["usage_percent"] == 4


def test_apple_gpu_does_not_count_shared_memory_as_dedicated():
    stats = {"Device Utilization %": 25, "In use system memory": 1234}
    card = {"IOClass": "AGXAccelerator", "PerformanceStatistics": stats}
    with patch.object(apple.subprocess, "run") as probe:
        probe.return_value.stdout = plistlib.dumps([card])
        status, devices, _ = apple.collect()
    assert status == "ok"
    assert devices is not None
    assert devices[0]["usage_percent"] == 25
    assert devices[0]["shared_memory_used_bytes"] == 1234
    assert devices[0]["total_bytes"] is None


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
    ids=["nvidia-columns", "nvidia-quote", "nvidia-index", "amd-row", "amd-index", "amd-all-bad"],
)
def test_gpu_probe_isolates_malformed_cards(monkeypatch, tool, output, expected):
    monkeypatch.setattr(base.platform, "system", lambda: "Linux")
    monkeypatch.setattr(base.shutil, "which", lambda name: name if name == tool else None)
    with patch.object(subprocess, "run", return_value=SimpleNamespace(stdout=output)):
        status, devices, reason = base.collect()
    assert status == ("partial" if expected else "unavailable")
    assert reason == "probe_failed"
    assert [device["index"] for device in devices or []] == expected
    if not expected:
        assert devices is None


def test_apple_gpu_isolates_malformed_cards():
    good = {"IOClass": "AGXAccelerator", "PerformanceStatistics": {"Device Utilization %": 25}}
    bad = {"IOClass": "AGXAccelerator", "PerformanceStatistics": "unavailable"}
    with patch.object(apple.subprocess, "run") as probe:
        probe.return_value.stdout = plistlib.dumps([good, bad, good])
        status, devices, reason = apple.collect()
        assert (status, reason) == ("partial", "probe_failed")
        assert devices
        assert [device["index"] for device in devices] == [0, 2]
        probe.return_value.stdout = plistlib.dumps([bad])
        assert apple.collect() == ("unavailable", None, "probe_failed")


async def test_gpu_nonfinite_metrics_are_null_in_sdk_and_json(tmp_path, monkeypatch):
    monkeypatch.setattr(base.platform, "system", lambda: "Linux")
    monkeypatch.setattr(base.shutil, "which", lambda name: name)
    outputs = {
        "rocm-smi": '{"card0": {"GPU use (%)": "NaN", "VRAM Total Memory (B)": "Infinity", '
        '"VRAM Total Used Memory (B)": "42"}}',
        "nvidia-smi": "0, Test, 65, inf, 1.5, -inf\n1, Test, NaN, 1e308, N/A, 37",
    }
    async with FlowLLM(launch=tmp_path) as app:
        with patch.object(
            subprocess, "run", side_effect=lambda cmd, **kw: SimpleNamespace(stdout=outputs[cmd[0]])
        ):
            result = await app.call("machine_status", sections=["gpu"])
    assert result.success
    section = result.answer["sections"]["gpu"]
    assert section["status"] == "ok"
    amd, first, second = section["data"]
    assert (amd["usage_percent"], amd["total_bytes"], amd["used_bytes"]) == (None, None, 42)
    assert (first["usage_percent"], first["total_bytes"], first["used_bytes"]) == (65, None, 1536 * 1024)
    assert first["temperature"] is None
    assert (second["usage_percent"], second["total_bytes"], second["temperature"]) == (None, None, 37)
    assert json.loads(json.dumps(result.answer, allow_nan=False)) == result.model_dump(mode="json")["answer"]


def test_apple_gpu_nonfinite_metrics_follow_missing_value_rules():
    stats = {"Device Utilization %": float("nan"), "In use system memory": float("inf")}
    card = {"IOClass": "AGXAccelerator", "PerformanceStatistics": stats}
    with patch.object(apple.subprocess, "run") as probe:
        probe.return_value.stdout = plistlib.dumps([card])
        status, devices, reason = apple.collect()
    assert (status, reason) == ("partial", "utilization_unavailable")
    assert devices
    assert devices[0]["usage_percent"] is None
    assert devices[0]["shared_memory_used_bytes"] is None
