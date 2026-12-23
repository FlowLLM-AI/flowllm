from collections.abc import Callable
from dataclasses import dataclass
from functools import cached_property
from logging import Logger

from ..core.graph import ComponentGraph
from ..core.paths import Paths
from ..core.registry import Registry
from ..schema import ApplicationConfig, Request, Settings


class BaseTask:
    input_model = Request
    output_model = None
    cpu = 1
    gpu = 0
    env: tuple[str, ...] = ()
    direct = False
    retryable = False
    reconcile = False

    async def run(self, ctx, args):
        raise NotImplementedError


@dataclass
class TaskContext:
    task_id: str
    paths: Paths
    config: ApplicationConfig
    logger: Logger
    report: Callable
    check_cancelled: Callable
    registry: Registry
    settings: Settings
    task_name: str

    @cached_property
    def task_dir(self):
        root = self.paths.workspace / "tasks" / self.task_name / self.task_id
        root.mkdir(parents=True, exist_ok=True)
        return root

    @cached_property
    def graph(self):
        return ComponentGraph(self, {}, lazy=True)

    async def component(self, kind: str, name: str = "default"):
        return await self.graph.get(kind, name)
