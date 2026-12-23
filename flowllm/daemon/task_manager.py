import asyncio
import json
import signal
import sys

import psutil

from ..schema.job import FlowError, now, uid
from .channel import LIMIT, encode
from .pages import collect_page, log_page
from .process import identity, signal_group
from .storage import digest


class TaskManager:
    def __init__(self, server):
        self.server = server
        self.store = server.store.tasks
        self.catalog = server.catalog
        self.cfg = server.config.daemon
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
        counts = self.store.counts(pending=True)
        return {
            "running": counts.get("running", 0),
            "queued": counts.get("queued", 0),
            "capacity": self.cfg.max_running,
            "states": counts,
        }

    def submit(self, caller, name, args, key, origin, *, direct=False, retry_of=None):
        if not key:
            raise FlowError("invalid_request")
        args = self.catalog.validate(name, args, direct)
        task = self.catalog.get(name)
        token = digest((caller.subject, key))
        signature = digest((name, args, retry_of))
        existing = self.store.lookup(token, signature)
        if existing:
            return {"task_id": existing["task_id"], "state": existing["state"], "reused": True}
        if self.server.stopping or self.server.service.blocked:
            raise FlowError("draining")
        resources = {"cpu": task.cpu, "gpu": task.gpu}
        if self.exceeds(resources, self.capacity()):
            raise FlowError("capacity_exceeded")
        queued = self.store.counts(pending=True).get("queued", 0)
        busy = len(self.runners) + len(self.unverified) >= self.cfg.max_running or self.exceeds(
            resources, self.remaining()
        )
        if busy and queued >= self.cfg.max_queued:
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
            "version": self.server.spec.version,
            "snapshot": self.server.plan.snapshot(name),
            "resources": resources,
        }
        self.store.insert(
            token, signature, record, args, self.catalog.get(name).reconcile, self.cfg.dedup_days * 86400
        )
        self.server.notify("task.submitted", record)
        self.pump()
        return {"task_id": tid, "state": "queued", "reused": False, "retry_of": retry_of}

    @staticmethod
    def exceeds(resources, capacity):
        return any(resources[k] > v for k, v in capacity.items())

    def capacity(self):
        return {k: getattr(self.cfg, k) for k in ("cpu", "gpu") if getattr(self.cfg, k) is not None}

    def remaining(self):
        remaining = self.capacity()
        if remaining:
            for tid in self.runners.keys() | self.unverified:
                current = self.store.get(tid)
                for k in remaining:
                    remaining[k] -= current["resources"][k]
        return remaining

    def pump(self):
        if self.server.stopping:
            return
        available = self.cfg.max_running - len(self.runners) - len(self.unverified)
        if available <= 0:
            return
        remaining = self.remaining()
        for row in self.store.rows(state="queued", pending=True):
            if not available:
                break
            error = None
            if row["snapshot"] != self.server.plan.snapshot(row["name"]):
                error = "version_unavailable"
            elif self.exceeds(row["resources"], self.capacity()):
                error = "capacity_exceeded"
            if error:
                self.server.notify("task.failed", self.store.save(row, state="failed", error=error))
                continue
            if self.exceeds(row["resources"], remaining):
                continue
            available -= 1
            for k in remaining:
                remaining[k] -= row["resources"][k]
            tid = row["task_id"]
            self.store.save(row, state="starting")
            self.runners[tid] = asyncio.create_task(self.launch(tid))

    async def capture_log(self, stream, path):
        limit = self.server.config.logging.max_file_mb * 1024**2
        try:
            with path.open("ab") as log:
                while block := await stream.read(16384):
                    if log.tell() + len(block) > limit:
                        log.seek(0)
                        log.truncate()
                        path.with_suffix(".log.truncated").touch()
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
            if row["snapshot"] != self.server.plan.snapshot(row["name"]):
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
            config = self.server.config
            credentials = {
                config.service.token_env,
                *config.access.tokens,
                config.service.web.auth.password_env,
            }
            allowed = {
                "HOME",
                "PATH",
                "LANG",
                "LC_ALL",
                "TMPDIR",
                "PYTHONPATH",
                "VIRTUAL_ENV",
                "LD_LIBRARY_PATH",
                "CUDA_VISIBLE_DEVICES",
                *self.catalog.get(row["name"]).env,
            } - credentials
            proc = await asyncio.create_subprocess_exec(
                sys.executable,
                "-m",
                "flowllm.task.runner",
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                start_new_session=True,
                env={k: v for k, v in self.server.child_env.items() if k in allowed},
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
            elif code <= 0 and self.store.get(tid)["state"] == "stopping":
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
        for suffix in (".log", ".log.truncated"):
            (self.logs / (tid + suffix)).unlink(missing_ok=True)

    def prune(self):
        for tid in self.store.candidates(self.cfg.retention_days, 500, policy=self.cfg):
            self.delete(tid)
        self.store.compact()

    def manage(self, req, caller):
        op = req.action
        if not caller.allows("manage_task", op):
            raise FlowError("forbidden")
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
        targets = caller.options("manage_task").get("targets")
        if op == "stats":
            counts = self.store.counts(owner, name, targets=targets)
            return {"states": counts, "total": sum(counts.values()), "sampled_at": now()}
        if op == "list":
            rows = ((f"task-{seq}", self.public(row)) for seq, row in self.store.page(req, owner, targets))
            return collect_page(rows, req.limit)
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
            if row["snapshot"] != self.server.plan.snapshot(row["name"]):
                raise FlowError("version_unavailable")
            return self.submit(
                caller, row["name"], self.store.params(req.task_id), req.request_key, {}, retry_of=req.task_id
            )
        if op == "delete":
            self.delete(req.task_id)
            return {"deleted": req.task_id}
        raise FlowError("unsupported_action")
