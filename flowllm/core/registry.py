from collections import defaultdict
from types import MappingProxyType


class Registry:
    def __init__(self):
        self.items = defaultdict(dict)

    @property
    def frozen(self):
        return isinstance(self.items, MappingProxyType)

    def register(self, kind, name, cls):
        if isinstance(self.items, MappingProxyType):
            raise RuntimeError("registry frozen")
        if name in self.items[kind]:
            raise ValueError(f"duplicate {kind}:{name}")
        from ..jobs import BaseJob
        from ..steps import BaseStep
        from ..task import BaseTask
        from .component import BaseComponent

        base = {"step": BaseStep, "task": BaseTask, "job": BaseJob}.get(kind, BaseComponent)
        if not issubclass(cls, base):
            raise TypeError(f"{kind}:{name} requires {base.__name__}")
        self.items[kind][name] = cls

    def get(self, kind, name):
        try:
            return self.items[kind][name]
        except KeyError:
            raise ValueError(f"unknown backend {kind}:{name}") from None

    def freeze(self):
        self.items = MappingProxyType({k: MappingProxyType(v) for k, v in self.items.items()})
