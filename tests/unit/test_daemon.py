import os
import time

import psutil
import pytest

from flowllm import Application, AppSpec, FlowError
from flowllm.core import Caller
from flowllm.daemon import Supervisor, TaskManager
from flowllm.daemon.channel import LIMIT, encode
from flowllm.daemon.pages import bounded_page
from flowllm.daemon.storage import Store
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


@pytest.mark.parametrize("action", ["list", "stats"])
def test_task_queries_require_permission_before_filtering(manager, action):
    reader = Caller("reader", {"manage_task": {"actions": ["get"]}})
    with pytest.raises(FlowError, match="forbidden"):
        manager.manage(ManageTaskRequest.validate({"action": action}), reader)


def test_paging_survives_insert_delete_and_filters_targets(manager, monkeypatch):
    from flowllm.daemon import storage

    def add(tid, owner="reader", name="counter", size=20):
        row = {"task_id": tid, "owner": owner, "name": name, "state": "running"}
        manager.store.insert(tid, "s", row, {}, False, 60)
        manager.store.save(row, state="succeeded", result="a" * size)

    add("old")
    add("second")
    add("hidden", name="other")
    add("first")
    add("unrelated", owner="unknown")
    caller = Caller("reader", {"manage_task": {"targets": ["counter"]}})

    def call(action="list", **params):
        return manager.manage(ManageTaskRequest.validate(dict(action=action, **params)), caller)

    first = call(limit=1)
    assert first["items"][0]["task_id"] == "first"
    assert first["next_cursor"].startswith("task-")
    add("new")
    second = call(limit=1, cursor=first["next_cursor"])
    assert second["items"][0]["task_id"] == "second"
    manager.delete("second")
    last = call(limit=1, cursor=second["next_cursor"])
    assert last["items"][0]["task_id"] == "old"
    assert last["next_cursor"] is None
    assert not call(state="failed")["items"]
    with pytest.raises(FlowError, match="cursor"):
        call(cursor="task-no")
    add("big1", size=LIMIT // 2)
    add("big2", size=LIMIT // 2)
    large = call()
    assert len(large["items"]) == 1
    assert call(cursor=large["next_cursor"])["items"][0]["task_id"] == "big1"

    def fail(*args):
        pytest.fail("stats must not read JSON payloads")

    monkeypatch.setattr(storage.json, "loads", fail)
    assert call("stats")["states"] == {"succeeded": 5}
    assert manager.summary()["running"] == 0


def test_existing_database_gets_stable_submission_order(tmp_path):
    import sqlite3

    path = tmp_path / "existing.db"
    db = sqlite3.connect(path)
    db.execute(
        "CREATE TABLE tasks(id TEXT PRIMARY KEY, owner TEXT, name TEXT, state TEXT, finished REAL, reconcile INTEGER, payload TEXT, params TEXT)"
    )
    db.executemany("INSERT INTO tasks(id,payload) VALUES(?,?)", [("old", '{"id":1}'), ("recent", '{"id":2}')])
    db.commit()
    db.close()
    for _ in range(2):
        store = Store(path)
        try:
            rows = list(store.tasks.page(ManageTaskRequest.validate({"action": "list"}), None, None))
            assert rows == [(2, {"id": 2}), (1, {"id": 1})]
        finally:
            store.close()


def test_older_daemon_writes_preserve_task_pagination(tmp_path):
    import sqlite3

    path = tmp_path / "shared.db"
    store = Store(path)
    store.tasks.insert(
        "one", "sig", {"task_id": "a", "owner": "me", "name": "job", "state": "queued"}, {}, False, 60
    )
    store.close()
    # An older writer knows only the original tasks table.
    db = sqlite3.connect(path)
    with db:
        db.execute("INSERT INTO tasks(id, payload) VALUES('b', '{}')")
        db.execute("DELETE FROM tasks WHERE id='a'")
        db.execute("INSERT INTO tasks(id, payload) VALUES('c', '{}')")
    db.close()
    store = Store(path)
    try:
        assert [tuple(r) for r in store.db.execute("SELECT seq,id FROM task_order ORDER BY seq")] == [
            (2, "b"),
            (3, "c"),
        ]
    finally:
        store.close()


async def test_log_severity_and_task_truncation(manager, caplog):
    import asyncio
    import logging

    from flowllm.daemon import ServiceManager
    from flowllm.daemon.pages import log_page

    manager.server.logger = logging.getLogger("worker-test")
    caplog.set_level(logging.WARNING)
    stream = asyncio.StreamReader()
    stream.feed_data(b"INFO:demo:normal\nERR")
    service = ServiceManager(manager.server)
    reader = asyncio.create_task(service.log_output(stream))
    await asyncio.sleep(0)
    stream.feed_data(b"OR:demo:failure\nWARNING:demo:last")
    stream.feed_eof()
    await reader
    assert [(r.levelname, r.getMessage()) for r in caplog.records if r.name == "worker-test"] == [
        ("ERROR", "worker ERROR:demo:failure"),
        ("WARNING", "worker WARNING:demo:last"),
    ]
    path = manager.logs / "job.log"
    manager.server.config.logging.max_file_mb = 1
    stream = asyncio.StreamReader()
    stream.feed_data(b"x" * 1024**2 + b"latest\n")
    stream.feed_eof()
    await manager.capture_log(stream, path)
    req = ManageTaskRequest.validate({"action": "logs", "task_id": "job"})
    assert log_page(path, req) == {"items": ["latest"], "next_cursor": None, "truncated": True}


async def test_acknowledge_only_after_completion_for_owner(manager, monkeypatch):
    from flowllm.components import DaemonClient

    row = {"task_id": "ack", "owner": "owner", "name": "task", "state": "running"}
    manager.store.insert("req", "hash", row, {}, True, 60)
    client = DaemonClient()

    async def dispatch(op, **data):
        return await manager.server.dispatch(dict(op=op, **data), False)

    monkeypatch.setattr(client, "internal", dispatch)
    caller = Caller("owner", {})
    with pytest.raises(FlowError, match="not_found"):
        await client.acknowledge("ack", caller=caller)
    manager.store.save(row, state="succeeded")
    with pytest.raises(FlowError, match="not_found"):
        await client.acknowledge("ack", caller=Caller("other", {}))
    with pytest.raises(FlowError, match="protected_task"):
        manager.delete("ack")
    assert await client.acknowledge("ack", caller=caller)
    manager.delete("ack")
