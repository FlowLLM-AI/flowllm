"""Machine backends share the request, cache and failure semantics."""

import asyncio
import sys
import threading
from types import SimpleNamespace
from unittest.mock import call, patch

import pytest
from pydantic import ValidationError

from flowllm import FlowLLMApp, register
from flowllm.plugins.machine.components.machine import BaseMachine, LocalMachine, base, local
from flowllm.plugins.machine.schema import ProbeResult, Section


@register("fixed")
class FixedMachine(BaseMachine):
    def read(self, key: Section) -> ProbeResult:
        if key == "gpu":
            raise OSError
        return "ok", {"section": key}, None


async def test_job_accepts_another_backend_and_isolates_failed_probes(tmp_path):
    class Host(FlowLLMApp):
        backends = (sys.modules[__name__],)

    components = {"machine": {"default": {"backend": "fixed"}}}
    async with Host(launch=tmp_path, components=components) as app:
        result = await app.call("machine_status")
        assert result.success
        assert result.answer["status"] == "partial"
        sections = result.answer["sections"]
        assert set(sections) == {"system", "cpu", "memory", "swap", "gpu", "disk", "network"}
        assert sections["gpu"]["reason"] == "probe_failed"
        assert sections["system"]["data"] == {"section": "system"}


@pytest.mark.parametrize("sections", [[], ["cpu", "cpu"], ["system", "typo"]])
async def test_invalid_sections_never_start_a_probe(tmp_path, sections):
    async with FlowLLMApp(launch=tmp_path) as app:
        machine = await app.component("machine")
        with patch.object(machine, "read") as read:
            assert not (await app.call("machine_status", sections=sections)).success
            with pytest.raises(ValidationError):
                await machine.status(sections)
            read.assert_not_called()


@pytest.mark.parametrize("key", ["", "typo"])
def test_unknown_probe_never_reads_network(key):
    with patch("psutil.net_io_counters") as network, pytest.raises(ValueError, match="unknown section"):
        LocalMachine().read(key)
    network.assert_not_called()


async def test_concurrent_job_and_sdk_share_probes_but_return_independent_data(tmp_path):
    async with FlowLLMApp(launch=tmp_path) as app:
        machine = await app.component("machine")
        assert isinstance(machine, LocalMachine)
        keys: list[Section] = ["memory", "cpu"]
        with (
            patch("psutil.cpu_percent", return_value=25) as cpu,
            patch.object(base, "monotonic", return_value=10) as clock,
        ):
            result, direct = await asyncio.gather(
                app.call("machine_status", sections=keys), machine.status(keys)
            )
            assert list(result.answer["sections"]) == keys
            assert result.answer["sections"] == direct["sections"]
            cpu.assert_called_once()
            direct["sections"]["cpu"]["data"]["usage_percent"] = 0
            assert result.answer["sections"]["cpu"]["data"]["usage_percent"] == 25
            clock.return_value += 6
            await machine.status(["cpu"])
            assert cpu.call_count == 2


async def test_cancelled_request_leaves_the_shared_probe_running():
    machine = LocalMachine()
    started, release = asyncio.Event(), threading.Event()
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


async def test_close_waits_for_a_submitted_sample_before_clearing_the_cache():
    machine = FixedMachine()
    with patch.object(machine, "read", wraps=machine.read) as read:
        await machine.start()
        await asyncio.gather(machine.status(["cpu"]), machine.close())
        async with machine:
            await machine.status(["cpu"])
    assert read.call_count == 2


async def test_standalone_and_managed_disks_keep_capacity_without_io_counters(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    workspace = tmp_path / "consumer"
    workspace.mkdir()
    with (
        patch("psutil.disk_usage", return_value=SimpleNamespace(total=100, free=40)) as usage,
        patch("psutil.disk_io_counters", return_value=None),
        patch("psutil.net_io_counters", side_effect=OSError),
    ):
        async with LocalMachine() as standalone:
            await standalone.status(["disk"])
            async with FlowLLMApp(workspace={"root": str(workspace)}) as app:
                managed = await app.component("machine")
                result = await app.call("machine_status", sections=["disk", "network"])
            assert not managed.is_started
            assert standalone.is_started
            assert standalone.app is None
    assert usage.call_args_list == [call(str(tmp_path.resolve())), call(str(workspace.resolve()))]
    disk, network = result.answer["sections"].values()
    assert disk["status"] == "partial"
    assert disk["data"] == {"total_bytes": 100, "available_bytes": 40}
    assert network["status"] == "unavailable"
    assert network["data"] is None
    assert disk["reason"] == network["reason"] == "counters_unavailable"


async def test_network_rate_resets_after_counter_reset_or_restart():
    machine = LocalMachine()
    counters = [SimpleNamespace(bytes_sent=n, bytes_recv=n) for n in (2, 10, 1, 20)]
    with (
        patch("psutil.net_io_counters", side_effect=counters) as probe,
        patch.object(base, "monotonic", return_value=0) as clock,
        patch.object(local, "monotonic", side_effect=[10, 12, 13, 15]),
    ):
        async with machine:
            for tick, expected in enumerate((None, 4, None)):
                clock.return_value = 6 * tick
                data = (await machine.status(["network"]))["sections"]["network"]["data"]
                assert data["bytes_sent_per_second"] == expected
        async with machine:
            data = (await machine.status(["network"]))["sections"]["network"]["data"]
            assert data == {"bytes_sent_per_second": None, "bytes_recv_per_second": None}
        probe.assert_called_with(nowrap=False)
