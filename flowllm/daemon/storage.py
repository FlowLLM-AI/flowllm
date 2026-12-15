"""Single-writer store. All transactions run inside the daemon process."""

import json
import sqlite3
import time
from hashlib import sha256

from ..schema.job import FlowError, now

FINAL = {"succeeded", "cancelled", "failed", "lost"}


def digest(value):
    return sha256(
        json.dumps(value, separators=(",", ":"), sort_keys=True, allow_nan=False).encode()
    ).hexdigest()


class Store:
    def __init__(self, path):
        self.db = sqlite3.connect(path)
        self.db.row_factory = sqlite3.Row
        self.db.executescript("""
        PRAGMA auto_vacuum=INCREMENTAL;
        CREATE TABLE IF NOT EXISTS tasks(
            id TEXT PRIMARY KEY, owner TEXT, name TEXT, state TEXT, finished REAL,
            reconcile INTEGER, payload TEXT, params TEXT);
        CREATE INDEX IF NOT EXISTS active ON tasks(state);
        CREATE INDEX IF NOT EXISTS by_owner ON tasks(owner,name);
        CREATE TABLE IF NOT EXISTS request_keys(
            key TEXT PRIMARY KEY, hash TEXT, target TEXT, expires REAL, deleted INTEGER DEFAULT 0);
        CREATE TABLE IF NOT EXISTS schedules(name TEXT PRIMARY KEY);
        CREATE TABLE IF NOT EXISTS service_state(name TEXT PRIMARY KEY, value TEXT);
        CREATE TABLE IF NOT EXISTS service_history(id INTEGER PRIMARY KEY, payload TEXT);
        """)
        self.tasks = TaskStore(self.db)

    def get(self, name, default=None):
        row = self.db.execute("SELECT value FROM service_state WHERE name=?", (name,)).fetchone()
        return json.loads(row[0]) if row else default

    def save(self, name, value):
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO service_state VALUES (?,?)", (name, json.dumps(value)))

    def event(self, kind, worker_id, **fields):
        with self.db:
            self.db.execute(
                "INSERT INTO service_history(payload) VALUES (?)",
                (json.dumps(dict(time=now(), kind=kind, worker_id=worker_id, **fields)),),
            )
            self.db.execute(
                "DELETE FROM service_history WHERE id NOT IN "
                "(SELECT id FROM service_history ORDER BY id DESC LIMIT 100)"
            )

    def history(self):
        return [
            json.loads(row[0])
            for row in self.db.execute("SELECT payload FROM service_history ORDER BY id DESC")
        ]

    def paused(self):
        return [r[0] for r in self.db.execute("SELECT name FROM schedules")]

    def pause(self, name, paused):
        with self.db:
            self.db.execute(
                "INSERT OR IGNORE INTO schedules VALUES (?)"
                if paused
                else "DELETE FROM schedules WHERE name=?",
                (name,),
            )

    def close(self):
        self.db.close()


class TaskStore:
    def __init__(self, db):
        self.db = db

    def lookup(self, key, signature=None):
        row = self.db.execute("SELECT * FROM request_keys WHERE key=?", (key,)).fetchone()
        if not row:
            return None
        if signature and signature != row["hash"]:
            raise FlowError("request_conflict")
        if row["deleted"]:
            raise FlowError("task_deleted")
        return self.get(row["target"])

    def insert(self, key, signature, record, params, reconcile, ttl):
        tid = record["task_id"]
        with self.db:
            self.db.execute(
                "INSERT INTO request_keys(key,hash,target,expires) VALUES(?,?,?,?)",
                (key, signature, tid, time.time() + ttl),
            )
            self.db.execute(
                "INSERT INTO tasks VALUES (?,?,?,?,NULL,?,?,?)",
                (
                    tid,
                    record["owner"],
                    record["name"],
                    record["state"],
                    int(reconcile),
                    json.dumps(record),
                    json.dumps(params),
                ),
            )

    def save(self, record, **changes):
        record.update(changes)
        ended = record["state"] in FINAL
        if ended:
            record.setdefault("finished_at", now())
        with self.db:
            self.db.execute(
                "UPDATE tasks SET state=?,payload=?,finished=coalesce(finished,?) WHERE id=?",
                (record["state"], json.dumps(record), time.time() if ended else None, record["task_id"]),
            )
        return record

    def get(self, tid):
        row = self.db.execute("SELECT payload FROM tasks WHERE id=?", (tid,)).fetchone()
        if not row:
            raise FlowError("not_found")
        return json.loads(row[0])

    def params(self, tid):
        return json.loads(self.db.execute("SELECT params FROM tasks WHERE id=?", (tid,)).fetchone()[0])

    def rows(self, owner=None, name=None, state=None, *, pending=False):
        args = []
        filters = ["finished IS NULL" if pending else "1"]
        for col, v in (("owner", owner), ("name", name), ("state", state)):
            if v is not None:
                filters.append(col + "=?")
                args.append(v)
        sql = "SELECT payload FROM tasks WHERE " + " AND ".join(filters) + " ORDER BY rowid"
        return [json.loads(row[0]) for row in self.db.execute(sql, args)]

    def acknowledge(self, tid):
        with self.db:
            self.db.execute("UPDATE tasks SET reconcile=0 WHERE id=?", (tid,))

    def candidates(self, days, limit, owner=None, name=None, policy=None, *, allowed=None):
        rows = self.db.execute(
            """SELECT id,state,finished,name FROM tasks WHERE finished IS NOT NULL AND reconcile=0
            AND (? IS NULL OR owner=?) AND (? IS NULL OR name=?) ORDER BY finished DESC""",
            (owner, owner, name, name),
        )
        ids = []
        for i, row in enumerate(rows):
            if allowed and not allowed(row["name"]):
                continue
            keep = policy.failure_days if policy and row["state"] == "failed" else days
            if row["finished"] < time.time() - keep * 86400 or (policy and i >= policy.history_limit):
                ids.append(row["id"])
        return ids[-limit:]

    def delete(self, tid):
        with self.db:
            changed = self.db.execute(
                "DELETE FROM tasks WHERE id=? AND reconcile=0 AND finished IS NOT NULL", (tid,)
            )
            if not changed.rowcount:
                raise FlowError("protected_task")
            self.db.execute("UPDATE request_keys SET deleted=1 WHERE target=?", (tid,))

    def compact(self):
        with self.db:
            self.db.execute("DELETE FROM request_keys WHERE deleted=1 AND expires<?", (time.time(),))
        self.db.execute("PRAGMA incremental_vacuum(128)")
