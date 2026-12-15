import asyncio
import contextlib
import json
import os
import signal
import sys
from collections import Counter

import psutil

from ..core.job_manager import page
from ..schema.job import FlowError, now, uid
from .channel import LIMIT, encode
from .storage import digest


def identity(proc):
    return proc.pid, psutil.Process(proc.pid).create_time()


def signal_group(pid, created, sig):
    with contextlib.suppress(psutil.NoSuchProcess, ProcessLookupError):
        if psutil.Process(pid).create_time() == created:
            os.killpg(pid, sig)


def bounded_page(rows, req):
    result = page(rows, req)
    # Keep room for the envelope and cursor even when several rows carry large results.
    remaining = LIMIT - 1024
    for i, item in enumerate(result["items"]):
        remaining -= len(encode(item))
        if remaining < 0:
            if not i:
                raise FlowError("too_large")
            result["items"] = result["items"][:i]
            result["next_cursor"] = str(int(req.cursor or 0) + i)
            break
    return result


def log_page(path, req, source=None):
    from collections import deque

    lines = deque(maxlen=5000)
    if path.exists():
        with path.open(errors="replace") as f:
            for line in f:
                if not source or f" {source} " in line:
                    lines.append(line.rstrip()[:4096])
    return dict(
        bounded_page(list(reversed(lines)), req),
        truncated=len(lines) == 5000 or path.with_name(path.name + ".1").exists(),
    )


class TaskManager:
    def __init__(self, server):
        self.server = server
        self.store = server.store.tasks
        self.catalog = server.app.tasks
        self.cfg = server.app.config.daemon
        self.live: dict[str, tuple[int, float]] = {}
        self.runners = {}
        self.unverified = set()
        self.logs = server.paths.logs / "tasks"
        self.logs.mkdir(exist_ok=True, parents=True, mode=0o700)

    def recover(self):
        for row in self.store.rows(pending=True):
            if row["state"] == "queued":
                continue
            try:
                alive = row.get("pid") and psutil.Process(row["pid"]).create_time() == row.get("created")
            except psutil.NoSuchProcess:
                alive = False
            except psutil.AccessDenied:
                alive = True
            # A child cannot run until we have persisted its identity and sent the handshake.
            self.store.save(row, state="unknown" if alive else "lost")
            if alive:
                self.unverified.add(row["task_id"])

    def recheck(self):
        for tid in self.unverified.copy():
            row = self.store.get(tid)
            try:
                if psutil.Process(row["pid"]).create_time() == row["created"]:
                    continue
            except psutil.AccessDenied:
                continue
            except psutil.NoSuchProcess:
                pass
            self.store.save(row, state="lost")
            self.unverified.remove(tid)
            self.pump()

    def summary(self):
        counts = Counter(r["state"] for r in self.store.rows(pending=True))
        return {
            "running": counts["running"],
            "queued": counts["queued"],
            "capacity": self.cfg.max_running,
            "states": counts,
        }

    def submit(self, caller, name, args, key, origin, *, direct=False, retry_of=None):
        if not key:
            raise FlowError("invalid_request")
        args = self.catalog.validate(name, args, direct)
        token = digest((caller.subject, key))
        signature = digest((name, args, retry_of))
        existing = self.store.lookup(token, signature)
        if existing:
            return {"task_id": existing["task_id"], "state": existing["state"], "reused": True}
        if self.server.stopping or self.server.service.blocked:
            raise FlowError("draining")
        if len(self.store.rows(pending=True)) >= self.cfg.max_running + self.cfg.max_queued:
            raise FlowError("queue_full")
        tid = uid()
        record = {
            "task_id": tid,
            "state": "queued",
            "name": name,
            "owner": caller.subject,
            "origin": origin,
            "progress": None,
            "submitted_at": now(),
            "retry_of": retry_of,
            "result": None,
            "error": None,
            "version": self.server.app.spec.version,
            "snapshot": self.server.snapshot,
        }
        self.store.insert(
            token, signature, record, args, self.catalog.get(name).reconcile, self.cfg.dedup_days * 86400
        )
        self.server.notify("task.submitted", record)
        self.pump()
        return {"task_id": tid, "state": "queued", "reused": False, "retry_of": retry_of}

    def pump(self):
        if self.server.stopping:
            return
        for row in self.store.rows(state="queued", pending=True):
            if len(self.runners) + len(self.unverified) >= self.cfg.max_running:
                break
            tid = row["task_id"]
            self.store.save(row, state="starting")
            self.runners[tid] = asyncio.create_task(self.launch(tid))

    async def capture_log(self, stream, path):
        limit = self.server.app.config.logging.max_file_mb * 1024**2
        try:
            with path.open("ab") as log:
                while block := await stream.read(16384):
                    if log.tell() + len(block) > limit:
                        log.seek(0)
                        log.truncate()
                    log.write(block)
                    log.flush()
        except OSError as exc:
            # Keep draining the pipe so a failed log write cannot block task completion.
            self.server.logger.warning("task log unavailable: %s", type(exc).__name__)
            while await stream.read(16384):
                pass

    async def launch(self, tid):
        row = self.store.get(tid)
        proc = None
        log_reader = None
        result = None
        state = "failed"
        error = "launch_failed"
        try:
            if row["snapshot"] != self.server.snapshot:
                raise FlowError("version_unavailable")
            if row["state"] == "stopping":
                state = "cancelled"
                return
            spec = dict(
                **self.server.bootstrap,
                id=tid,
                task=row["name"],
                snapshot=row["snapshot"],
                args=self.store.params(tid),
            )
            raw = encode(spec)
            config = self.server.app.config
            credentials = {config.service.token_env, *config.access.tokens}
            proc = await asyncio.create_subprocess_exec(
                sys.executable,
                "-m",
                "flowllm.task.runner",
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                start_new_session=True,
                env={k: v for k, v in os.environ.items() if k not in credentials},
                limit=LIMIT,
            )
            assert proc.stdin is not None
            assert proc.stdout is not None
            assert proc.stderr is not None
            pid, born = identity(proc)
            self.live[tid] = (pid, born)
            log_reader = asyncio.create_task(self.capture_log(proc.stderr, self.logs / (tid + ".log")))
            row = self.store.save(self.store.get(tid), pid=pid, created=born)
            if row["state"] == "stopping":
                state = "cancelled"
                return
            received = False
            async with asyncio.timeout(self.cfg.startup_timeout):
                proc.stdin.write(raw)
                await proc.stdin.drain()
                first = await proc.stdout.readline()
                if not first:
                    raise FlowError("launch_failed")
                hello = json.loads(first)
                if hello["kind"] != "ready":
                    raise FlowError(hello.get("code", "launch_failed"))
                row = self.store.get(tid)
                if row["state"] == "stopping":
                    state = "cancelled"
                    return
                self.store.save(row, state="running", started_at=now())
                self.server.notify("task.started", row)
                proc.stdin.write(b"go\n")
                await proc.stdin.drain()
                proc.stdin.close()
            async for line in proc.stdout:
                msg = json.loads(line)
                kind = msg["kind"]
                if kind == "progress":
                    self.store.save(self.store.get(tid), progress=msg["value"])
                elif kind == "result":
                    received = True
                    result = msg["value"]
                elif kind == "error":
                    error = msg["code"]
                elif kind == "cancelled":
                    state = "cancelled"
            code = await proc.wait()
            if code == 0 and received:
                state = "succeeded"
            elif self.store.get(tid)["state"] == "stopping" and (code <= 0 or state == "cancelled"):
                state = "cancelled"
        except Exception as exc:
            if self.store.get(tid)["state"] == "stopping":
                state = "cancelled"
            elif isinstance(exc, TimeoutError):
                error = "startup_timeout"
            else:
                error = exc.code if isinstance(exc, FlowError) else type(exc).__name__
        finally:
            if proc and proc.returncode is None:
                if tid in self.live:
                    signal_group(*self.live[tid], signal.SIGKILL)
                else:
                    proc.kill()
                await proc.wait()
            if log_reader:
                await asyncio.gather(log_reader, return_exceptions=True)
            row = self.store.save(
                self.store.get(tid),
                state=state,
                error=error if state == "failed" else None,
                result=result if state == "succeeded" else None,
                exit_code=proc.returncode if proc else None,
            )
            self.server.notify("task." + state, row)
            self.runners.pop(tid, None)
            self.live.pop(tid, None)
            self.pump()

    def stop(self, row, grace):
        tid = row["task_id"]
        if row["state"] == "queued":
            self.store.save(row, state="cancelled")
            self.server.notify("task.cancelled", row)
        elif row["state"] in ("starting", "running"):
            self.store.save(row, state="stopping")
            if tid in self.live:
                signal_group(*self.live[tid], signal.SIGTERM)
                asyncio.get_running_loop().call_later(grace, self.force, tid)
        return self.public(row)

    def force(self, tid):
        if tid in self.live:
            signal_group(*self.live[tid], signal.SIGKILL)

    def public(self, row):
        data = {k: v for k, v in row.items() if k not in {"owner", "snapshot", "created"}}
        data["resources"] = self.server.sampler.by_task.get(row["task_id"])
        if row["state"] == "queued":
            data["waiting_for"] = "capacity"
        return data

    def delete(self, tid):
        self.store.delete(tid)
        (self.logs / (tid + ".log")).unlink(missing_ok=True)

    def prune(self):
        for tid in self.store.candidates(self.cfg.retention_days, 500, policy=self.cfg):
            self.delete(tid)
        self.store.compact()

    def manage(self, req, caller):
        op = req.action
        owner = None if caller.rules is None else caller.subject

        def allowed(name):
            return caller.allows("manage_task", op, name)

        name = getattr(req, "name", None)
        if name and not allowed(name):
            raise FlowError("not_found")
        if op == "types":
            return [
                self.catalog.describe(n) for n in self.catalog.types if (not name or n == name) and allowed(n)
            ]
        if op == "submit":
            return self.submit(caller, req.name, req.args, req.request_key, {}, direct=True)
        if op in ("list", "stats"):
            rows = [
                r for r in self.store.rows(owner, name, getattr(req, "state", None)) if allowed(r["name"])
            ]
            if op == "stats":
                return {"states": Counter(r["state"] for r in rows), "total": len(rows), "sampled_at": now()}
            return bounded_page([self.public(r) for r in reversed(rows)], req)
        if op == "cleanup":
            ids = self.store.candidates(req.retention_days, req.limit, owner, name, allowed=allowed)
            if not req.dry_run:
                for tid in ids:
                    self.delete(tid)
            return {"candidates": ids, "deleted": [] if req.dry_run else ids, "dry_run": req.dry_run}
        row = self.store.get(req.task_id)
        if (owner is not None and row["owner"] != owner) or not allowed(row["name"]):
            raise FlowError("not_found")
        if op == "get":
            return self.public(row)
        if op == "logs":
            return log_page(self.logs / (req.task_id + ".log"), req)
        if op == "stop":
            return self.stop(row, req.grace_seconds)
        if op == "retry":
            if row["state"] != "failed" or not self.catalog.get(row["name"]).retryable:
                raise FlowError("unsupported_action")
            if row["snapshot"] != self.server.snapshot:
                raise FlowError("version_unavailable")
            return self.submit(
                caller, row["name"], self.store.params(req.task_id), req.request_key, {}, retry_of=req.task_id
            )
        if op == "delete":
            self.delete(req.task_id)
            return {"deleted": req.task_id}
        raise FlowError("unsupported_action")
