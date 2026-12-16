import asyncio
import logging
from functools import cached_property

from .. import builtin
from .._version import __version__
from ..config import assemble
from ..jobs import StreamJob
from ..plugin import PluginManager
from ..schema import AppSpec, FlowError
from ..schema.job import uid
from ..task import TaskCatalog
from .events import EventBus
from .graph import ComponentGraph
from .job_manager import JobManager
from .paths import Paths
from .registry import Registry
from .schedules import Schedules
from .scope import Caller, current_caller


def _job_name(name, arguments):
    # A positional target leaves job_name available as an ordinary business argument.
    if name is None:
        name = arguments.pop("job_name", None)
    if not isinstance(name, str) or not name:
        raise TypeError("expected a job name")
    return name


class Application:
    spec = AppSpec("flowllm", __version__)

    @classmethod
    def plan(cls, config, managed):
        registry = Registry()
        builtin.register(registry)
        if cls.spec.register:
            cls.spec.register(registry)
        plugins = PluginManager(registry)
        settings = assemble(cls.spec, config, managed, plugins)
        registry.freeze()
        return registry, settings, plugins

    def __init__(
        self,
        *,
        logger=None,
        borrowed=None,
        daemon_client=None,
        worker_id=None,
        scheduler=False,
        launch=None,
        scope=None,
        lazy_components=False,
        **config,
    ):
        self.registry, self.config, self.plugins = self.plan(config, daemon_client is not None)
        self.paths = Paths.resolve(self.spec.app_name, self.config.workspace_dir, launch)
        self.logger = logger if logger is not None else logging.getLogger(self.spec.app_name)
        self.worker_id = worker_id or uid()
        self.scheduler = scheduler
        self.started = False
        self._lock = asyncio.Lock()
        self.scope = scope or Caller()
        self.events = EventBus(self.spec.app_name)
        self.daemon = daemon_client
        borrowed = dict(borrowed or {})
        if self.daemon:
            borrowed["daemon_client"] = {"default": self.daemon}
        self.graph = ComponentGraph(self, borrowed, lazy=lazy_components)
        self.schedules = Schedules(self)
        self.job_manager = JobManager(self)

    @cached_property
    def tasks(self) -> TaskCatalog:
        return TaskCatalog(self.registry)

    async def start(self):
        async with self._lock:
            if self.started:
                return
            try:
                await self.graph.start()
                if self.scheduler:
                    await self.job_manager.start()
                self.started = True
            except BaseException:
                await self._close()
                raise

    async def _close(self):
        self.started = False
        await self.job_manager.close()
        await self.events.close()
        await self.graph.close()

    async def close(self):
        async with self._lock:
            await self._close()

    async def __aenter__(self):
        await self.start()
        return self

    async def __aexit__(self, *exc):
        await self.close()

    async def call(self, job_name=None, /, **arguments):
        job_name = _job_name(job_name, arguments)
        if not self.started:
            raise FlowError("not_started")
        return await self.job_manager.call(
            job_name, arguments, (current_caller.get() or self.scope).within(self.scope)
        )

    def stream(self, job_name=None, /, **arguments):
        job_name = _job_name(job_name, arguments)
        if not self.started:
            raise FlowError("not_started")
        caller = (current_caller.get() or self.scope).within(self.scope)
        job = self.job_manager.get_visible(job_name, caller)
        if not isinstance(job, StreamJob):
            raise FlowError("not_found")
        return job.stream(arguments, caller)
