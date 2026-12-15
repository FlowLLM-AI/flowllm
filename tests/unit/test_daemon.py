import os
import time

import psutil
import pytest

from flowllm import Application, AppSpec, FlowError
from flowllm.core import Caller
from flowllm.daemon import Supervisor, TaskManager
from flowllm.daemon.channel import LIMIT, encode
from flowllm.daemon.storage import Store
from flowllm.daemon.task_manager import bounded_page
from flowllm.schema import ManageTaskRequest


@pytest.fixture
def manager(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    server = Supervisor(Application, {"workspace_dir": str(tmp_path), "daemon": {"max_running": 1}})
    server.store = Store(tmp_path / "state.db")
    try:
        yield TaskManager(server)
    finally:
        server.store.close()


def test_recovery_does_not_duplicate_unverified_processes(manager):
    process = psutil.Process()
    record = {"owner": "owner", "state": "starting", "name": "test"}
    manager.store.insert("k1", "s", dict(record, task_id="pre_start"), {}, False, 100)
    live = dict(record, state="running", pid=os.getpid(), created=process.create_time())
    manager.store.insert("k2", "s", dict(live, task_id="live"), {}, False, 100)
    manager.store.insert("k3", "s", dict(live, task_id="reused", created=0), {}, False, 100)
    manager.recover()
    assert manager.store.get("pre_start")["state"] == "lost"
    assert manager.store.get("reused")["state"] == "lost"
    assert manager.store.get("live")["state"] == "unknown"
    manager.recheck()
    assert manager.unverified == {"live"}
    manager.store.save(manager.store.get("live"), created=0)
    manager.recheck()
    assert manager.store.get("live")["state"] == "lost"
    assert not manager.unverified


def test_cleanup_enforces_owner_and_filters_before_limit(manager, monkeypatch):
    caller = Caller("user", {"manage_task": {"targets": ["visible"]}})
    start = time.time()
    for i, (owner, name) in enumerate((("user", "other"), ("second", "visible"), ("user", "visible"))):
        row = {"task_id": str(i), "owner": owner, "name": name, "state": "running"}
        manager.store.insert(str(i), "sig", row, {}, False, 864000)
        monkeypatch.setattr(time, "time", lambda now=start + i: now)
        manager.store.save(row, state="succeeded")
    monkeypatch.setattr(time, "time", lambda: start + 3 * 86400)
    req = {"action": "cleanup", "limit": 1, "retention_days": 1}
    assert manager.manage(ManageTaskRequest.validate(req), caller)["candidates"] == ["2"]
    assert manager.manage(ManageTaskRequest.validate({**req, "dry_run": False}), caller)["deleted"] == ["2"]
    assert [r["task_id"] for r in manager.store.rows()] == ["0", "1"]
    for tid in ("0", "1"):
        with pytest.raises(FlowError, match="not_found"):
            manager.manage(ManageTaskRequest.validate({"action": "get", "task_id": tid}), caller)


def test_large_page_keeps_valid_cursor():
    rows = ["x" * (LIMIT // 3)] * 4
    first = bounded_page(rows, ManageTaskRequest.validate({"action": "list"}))
    assert len(encode({"answer": first})) <= LIMIT
    assert first["next_cursor"] == "2"
    second = bounded_page(
        rows, ManageTaskRequest.validate({"action": "list", "cursor": first["next_cursor"]})
    )
    assert second["next_cursor"] is None
    assert first["items"] + second["items"] == rows


def test_daemon_uses_default_workspace(tmp_path, monkeypatch):
    from flowllm.config import loader

    class Example(Application):
        spec = AppSpec("example", "1", "example:defaults.yaml")

    resource = loader.resource
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(
        loader,
        "resource",
        lambda ref: {"workspace_dir": "custom"} if ref == Example.spec.defaults else resource(ref),
    )
    daemon = Supervisor(Example, {})
    assert daemon.paths.workspace == Example().paths.workspace == tmp_path / "custom"
    assert daemon.bootstrap["config"]["workspace_dir"] == str(tmp_path / "custom")
    assert Supervisor(Example, {"workspace_dir": "explicit"}).paths.workspace == tmp_path / "explicit"
