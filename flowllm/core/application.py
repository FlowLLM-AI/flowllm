import asyncio
import logging
from types import ModuleType
from typing import ClassVar

from .._version import __version__
from ..jobs import StreamJob
from ..jobs.executor import JobManager
from ..schema import AppSpec, FlowError
from ..schema.config import Profile
from ..schema.job import uid
from .access.policy import Caller, current_caller
from .events import EventBus
from .graph import ComponentGraph
from .schedules import Schedules


class Application:
    spec = AppSpec("flowllm", __version__)
    modules: ClassVar[tuple[ModuleType, ...]] = ()

    profiles: ClassVar[dict[str, Profile]] = {}

    @classmethod
    def app_settings(cls, config):
        profile = cls.profiles.get(config.profile)
        model = profile.settings_model if profile and profile.settings_model else cls.spec.settings_model
        return model.model_validate(config.app)

    @classmethod
    def plan(cls, config, managed=False, **options):
        from ..config.plan import compile_plan

        return compile_plan(cls, config, managed, **options)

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
        runtime_plan=None,
        **config,
    ):
        if runtime_plan is not None and config:
            raise ValueError("cannot override a compiled plan")
        plan = runtime_plan or self.plan(config, daemon_client is not None, launch=launch, borrowed=borrowed)
        self.runtime_plan = plan
        self.registry, self.config, self.plugins, self.paths = (
            plan.registry,
            plan.config,
            plan.plugins,
            plan.paths,
        )
        self.settings = self.app_settings(self.config)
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

    def _caller(self) -> Caller:
        if not self.started:
            raise FlowError("not_started")
        return (current_caller.get() or self.scope).within(self.scope)

    async def call(self, job_name: str, /, **arguments):
        return await self.job_manager.call(job_name, arguments, self._caller())

    def stream(self, job_name: str, /, **arguments):
        caller = self._caller()
        job = self.job_manager.get_visible(job_name, caller)
        if not isinstance(job, StreamJob):
            raise FlowError("not_found")
        return job.stream(arguments, caller)
