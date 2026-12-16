from collections.abc import Callable
from contextlib import asynccontextmanager
from dataclasses import dataclass
from logging import Logger

from ..core.graph import ComponentGraph
from ..core.paths import Paths
from ..core.registry import Registry
from ..schema import ApplicationConfig, Request


class BaseTask:
    input_model = Request
    output_model = None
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

    @asynccontextmanager
    async def component(self, kind: str, name: str):
        graph = ComponentGraph(self, {}, lazy=True)
        key = kind, name
        try:
            await graph.start(key)
            yield graph.items[key]
        finally:
            await graph.close()
