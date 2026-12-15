import asyncio
import fcntl
import signal
import time
from collections import deque
from types import SimpleNamespace

import psutil

from ..core import Caller, Paths
from ..core.logging import file_logger, prune_logs
from ..schema import FlowError, ManageServiceRequest, ManageTaskRequest
from ..task import TaskCatalog
from .channel import Channel
from .resources import Sampler
from .service_manager import ServiceManager
from .storage import Store, digest
from .task_manager import TaskManager


class Supervisor:
    def __init__(self, cls, config):
        registry, settings, plugins = cls.plan(config, True)
        self.paths = Paths.resolve(cls.spec.app_name, settings.workspace_dir)
        settings.workspace_dir = str(self.paths.workspace)
        config = {**config, "workspace_dir": settings.workspace_dir}
        self.bootstrap = {
            "module": cls.__module__,
            "name": cls.__name__,
            "config": config,
            "launch": str(self.paths.launch),
        }
        self.channel = Channel(self.paths, self.dispatch)
        self.stopping = False
        self.events = deque(maxlen=256)
        self.app = SimpleNamespace(
            spec=cls.spec, config=settings, tasks=TaskCatalog(registry), plugins=plugins
        )
        self.snapshot = digest(
            (self.app.spec.version, self.app.plugins.loaded, self.app.config.model_dump(mode="json"))
        )
        self.sampler = Sampler()

    def notify(self, kind, row):
        self.events.append({"kind": kind, "task_id": row["task_id"], "origin": row["origin"]})

    def take_events(self):
        events = list(self.events)
        self.events.clear()
        return events

    async def dispatch(self, msg, local):
        op = msg["op"]
        if local:
            if op != "local":
                raise FlowError("forbidden")
            if msg["request"]["action"] == "stop":
                self.stopping = True
                return {"state": "stopping"}
            req = ManageServiceRequest.validate(msg["request"])
            if req.action not in ("status", "restart"):
                raise FlowError("forbidden")
            return self.service.manage(req, Caller(), local=True)
        if op == "heartbeat":
            return self.service.heartbeat(msg)
        if op == "confirm":
            return self.service.confirm(msg["restart_id"])
        if op == "schedules":
            return {"paused": self.store.paused(), "drained": self.service.drained}
        if op == "schedule":
            if self.service.state != "running":
                raise FlowError("stale_worker")
            self.store.pause(msg["name"], msg["paused"])
            return True
        if op == "ack":
            self.store.tasks.acknowledge(msg["task_id"])
            return True
        if op == "lookup":
            row = self.store.tasks.lookup(digest((msg["subject"], msg["request_key"])))
            return self.tasks.public(row) if row else None
        caller = Caller(**msg["caller"])
        if op == "submit":
            return self.tasks.submit(caller, msg["name"], msg["args"], msg["request_key"], msg["origin"])
        if op == "task":
            req = ManageTaskRequest.validate(msg["request"])
            if not caller.allows("manage_task", req.action):
                raise FlowError("forbidden")
            return self.tasks.manage(req, caller)
        if op == "service" and caller.rules is None and caller.protocol == "http":
            req = ManageServiceRequest.validate(msg["request"])
            result = self.service.manage(req, caller)
            if req.action in {"drain", "resume"}:
                # A replayed request may refer to an older operation. Return the current state too.
                return dict(result, drained=self.service.drained)
            return result
        raise FlowError("forbidden")

    async def maintenance(self):
        me = psutil.Process()
        cleanup = 0
        while not self.stopping:
            identities = {"daemon": (me.pid, me.create_time()), **self.tasks.live}
            if self.service.worker:
                identities["worker"] = self.service.worker
            try:
                self.tasks.recheck()
                await asyncio.to_thread(self.sampler.sample, identities)
                if time.monotonic() >= cleanup:
                    self.tasks.prune()
                    await asyncio.to_thread(
                        prune_logs, self.paths, self.app.config.logging, set(self.tasks.runners)
                    )
                    cleanup = time.monotonic() + self.app.config.daemon.cleanup_interval
            except Exception as exc:
                self.logger.warning("daemon maintenance %s", type(exc).__name__)
            await asyncio.sleep(2)

    async def run(self):
        root = self.paths.daemon
        root.mkdir(exist_ok=True, parents=True, mode=0o700)
        if root.is_symlink() or any(p.is_symlink() for p in root.iterdir()):
            raise FlowError("unsafe_workspace")
        root.chmod(0o700)
        with (root / "daemon.lock").open("a") as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise FlowError("already_running") from None
            self.logger = file_logger(self.paths, self.app.config.logging)
            self.store = Store(root / "state.db")
            self.service = ServiceManager(self)
            self.tasks = TaskManager(self)
            self.tasks.recover()
            loop = asyncio.get_running_loop()
            for sig in (signal.SIGTERM, signal.SIGINT):
                loop.add_signal_handler(sig, setattr, self, "stopping", True)
            await self.channel.start()
            maintenance = asyncio.create_task(self.maintenance())
            try:
                self.tasks.pump()
                await self.service.monitor()
            finally:
                self.stopping = True
                maintenance.cancel()
                await asyncio.gather(maintenance, return_exceptions=True)
                await self.service.stop()
                if self.tasks.runners:
                    await asyncio.gather(*self.tasks.runners.values(), return_exceptions=True)
                await self.channel.close()
                self.store.close()
                for h in self.logger.handlers:
                    h.close()
