import asyncio
import logging
import signal
import sys
import time

from ..jobs.executor import page
from ..schema.job import FlowError, uid
from .channel import encode
from .pages import log_page
from .process import identity, signal_group
from .storage import digest


class ServiceManager:
    def __init__(self, server):
        self.server = server
        self.store = server.store
        self.worker = None
        self.wid = None
        self.process = None
        self.state = "starting"
        self.pulse = {}
        self.last_seen = 0
        self.restart = None
        self.next_env = None
        self.started = time.monotonic()
        self.restarts = 0
        self.drained = self.store.get("maintenance", False)
        self.operations = self.store.get("operations", {})
        for result in self.operations.values():
            if result["answer"]["state"] in {"reserved", "restarting"}:
                result["answer"]["state"] = "interrupted"
        self.readers = set()

    @property
    def blocked(self):
        return self.drained or self.state != "running"

    def status(self, restart_id=None):
        stale = time.monotonic() - self.last_seen > 5
        server = self.server
        data = {
            "app_name": server.spec.app_name,
            "profile": server.config.profile,
            "instance": server.paths.instance,
            "version": server.spec.version,
            "state": self.state,
            "ready": not stale and not self.blocked,
            "worker_id": self.wid,
            "pid": self.worker[0] if self.worker else None,
            "restart_count": self.restarts,
            "uptime_seconds": int(time.monotonic() - self.started),
            "drained": self.drained,
            "jobs": dict(**self.pulse, stale=stale),
            "tasks": server.tasks.summary(),
            "resources": server.sampler.snapshot,
        }
        if restart_id:
            item = next(
                (
                    v["answer"]
                    for v in self.operations.values()
                    if v["answer"].get("restart_id") == restart_id
                ),
                None,
            )
            if not item:
                raise FlowError("not_found")
            data["restart"] = item
        return data

    def manage(self, req, caller, local=False):
        op = req.action
        if op == "status":
            return self.status(req.restart_id)
        if op == "history":
            return page(self.store.history(), req)
        if op == "diagnose":
            return dict(
                self.status(),
                heartbeat_age=round(time.monotonic() - self.last_seen, 2) if self.last_seen else None,
                recent=self.store.history()[:5],
            )
        if op == "logs":
            return log_page(self.server.paths.logs / "app.log", req, req.source)
        key = digest((caller.subject, req.request_key))
        signature = digest(req.model_dump())
        if key in self.operations:
            previous = self.operations[key]
            if previous["hash"] != signature:
                raise FlowError("request_conflict")
            return previous["answer"]
        if req.expected_worker_id and req.expected_worker_id != self.wid:
            raise FlowError("stale_worker")
        if self.restart:
            raise FlowError("request_conflict")
        if op == "restart":
            # Keep credentials outside persisted operation records. Validate before draining.
            self.next_env = self.server.resolve_environment()
            answer = {"state": "reserved", "restart_id": uid(), "worker_id": uid()}
            self.restart = answer
            asyncio.get_running_loop().call_later(10, self.expire, answer["restart_id"])
            if local:
                asyncio.get_running_loop().call_soon(self.confirm, answer["restart_id"])
        else:
            self.drained = op == "drain"
            self.store.save("maintenance", self.drained)
            answer = {"worker_id": self.wid, "state": "draining" if self.drained else "resuming"}
        self.operations[key] = {"hash": signature, "answer": answer}
        if len(self.operations) > 512:
            self.operations.pop(next(iter(self.operations)))
        self.store.save("operations", self.operations)
        return answer

    def expire(self, rid):
        if self.restart and self.restart["restart_id"] == rid and self.restart["state"] == "reserved":
            self.restart["state"] = "expired"
            self.next_env = None
            self.restart = None
            self.store.save("operations", self.operations)

    def confirm(self, rid):
        if self.restart and self.restart["restart_id"] == rid and self.restart["state"] == "reserved":
            self.restart["state"] = "restarting"
            self.store.save("operations", self.operations)
            self.state = "restarting"

    def heartbeat(self, msg):
        self.pulse = msg["summary"]
        self.last_seen = time.monotonic()
        if self.state == "starting":
            self.state = "running"
            self.store.event("started", self.wid)
            self.server.logger.info("daemon ready worker=%s", self.wid)
            if self.restart and self.restart["worker_id"] == self.wid:
                self.restart["state"] = "ready"
                self.store.save("operations", self.operations)
                self.restart = None
        return {"drained": self.blocked, "events": self.server.take_events()}

    async def log_output(self, stream):
        levels = logging.getLevelNamesMapping()

        def emit(raw):
            text = raw.decode(errors="replace").rstrip("\r")
            level = levels.get(text.partition(":")[0], logging.INFO)
            self.server.logger.log(level, "worker %s", text)

        pending = b""
        while data := await stream.read(8192):
            *lines, pending = (pending + data).split(b"\n")
            for line in lines:
                emit(line)
            if len(pending) >= 65536:
                emit(pending)
                pending = b""
        if pending:
            emit(pending)

    async def start(self):
        self.state = "starting"
        self.last_seen = 0
        self.pulse = {}
        self.wid = self.restart["worker_id"] if self.restart else uid()
        endpoint = self.server.channel.new_worker()
        payload = dict(**self.server.bootstrap, endpoint=endpoint, worker_id=self.wid)
        p = self.process = await asyncio.create_subprocess_exec(
            sys.executable,
            "-m",
            "flowllm.daemon.worker",
            env=self.server.child_env,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.STDOUT,
            start_new_session=True,
            limit=1024 * 1024,
        )
        assert p.stdin is not None
        assert p.stdout is not None
        self.worker = identity(p)
        drain = asyncio.create_task(self.log_output(p.stdout))
        self.readers.add(drain)
        drain.add_done_callback(self.readers.discard)
        p.stdin.write(encode(payload))
        await p.stdin.drain()
        p.stdin.close()
        self.deadline = time.monotonic() + self.server.config.daemon.startup_timeout

    async def stop(self):
        if self.worker and self.process and self.process.returncode is None:
            signal_group(*self.worker, signal.SIGTERM)
            try:
                await asyncio.wait_for(self.process.wait(), self.server.config.daemon.drain_timeout)
            except TimeoutError:
                signal_group(*self.worker, signal.SIGKILL)
                await self.process.wait()
        self.worker = None
        self.server.channel.worker = None

    async def monitor(self):
        failures = 0
        await self.start()
        while not self.server.stopping:
            await asyncio.sleep(0.1)
            if self.server.stopping:
                break
            if self.state == "restarting" and self.restart:
                self.store.event("restart", self.wid, restart_id=self.restart["restart_id"])
                await self.stop()
                self.restarts += 1
                self.server.child_env = self.next_env
                self.next_env = None
                await self.start()
            elif (
                self.worker
                and self.process
                and (
                    self.process.returncode is not None
                    or (self.state == "starting" and time.monotonic() > self.deadline)
                )
            ):
                self.store.event("crashed", self.wid, exit_code=self.process.returncode)
                if self.restart:
                    self.next_env = None
                    self.restart["state"] = "failed"
                    self.store.save("operations", self.operations)
                    self.restart = None
                await self.stop()
                self.state = "failed"
                failures += 1
                if failures <= 3:
                    await asyncio.sleep(0.25 * 2**failures)
                    if not self.server.stopping:
                        self.restarts += 1
                        try:
                            self.server.child_env = self.server.resolve_environment()
                        except FlowError:
                            self.server.logger.warning("Invalid environment, recovering with previous values")
                        await self.start()
            elif self.state == "running" and time.monotonic() > self.deadline:
                failures = 0
