import asyncio
from itertools import chain

from ..schema import FlowError
from .dependencies import Dependency


class ComponentGraph:
    def __init__(self, app, borrowed, *, lazy=False):
        self.app = app
        self.lazy = lazy
        self.items = {}
        self.edges = {}
        self.started = {}
        for kind, instances in borrowed.items():
            for name, obj in instances.items():
                if not obj.is_started:
                    raise ValueError(f"borrowed {kind}.{name} must already be running")
                self.items[kind, name] = obj
                self.edges[kind, name] = []
        self.borrowed = set(self.items)
        if not lazy:
            for key in self.configured():
                self._load(key)

    def configured(self):
        for kind, names in self.app.config.components.items():
            for name in names:
                yield kind, name

    def names(self, kind: str) -> tuple[str, ...]:
        """List configured and borrowed instances in order without starting them."""
        keys = chain(self.configured(), self.items)
        return tuple(dict.fromkeys(name for group, name in keys if group == kind))

    def _load(self, key, stack=()):
        if key in self.items:
            return self.items[key]
        if key in stack:
            raise ValueError(f"component cycle {[*stack, key]}")
        kind, name = key
        params = self.app.config.components.get(kind, {}).get(name)
        if params is None:
            return None
        cls = self.app.registry.get(kind, params.get("backend"))
        obj = cls(name=name, **params)
        obj.app = self.app
        dependencies = []
        for attr, dep in vars(obj).copy().items():
            if isinstance(dep, Dependency):
                target = dep.base_cls.component_type, dep.name
                value = self.resolve(
                    *target, dep.base_cls, dep.optional, f"components.{kind}.{name}.{attr}", (*stack, key)
                )
                if value is not None:
                    dependencies.append(target)
                setattr(obj, attr, value)
        self.items[key] = obj
        self.edges[key] = dependencies
        return obj

    def resolve(self, kind, name, cls, optional, path, stack=()):
        if optional and not name:
            return None
        obj = self._load((kind, name), stack)
        if obj is None and kind == "daemon_client" and self.lazy:
            raise FlowError("daemon_unavailable", f"{path} requires a managed service")
        if not isinstance(obj, cls):
            raise ValueError(f"{path}: expected {cls.__name__} at {kind}.{name}")
        return obj

    async def start(self):
        if not self.lazy:
            for key in self.items:
                await self.get(*key)

    async def get(self, kind: str, name: str):
        """Return a running instance, starting its dependencies on demand."""
        key = kind, name
        component = self._load(key)
        if component is None:
            raise FlowError("not_found")
        if component.is_started:
            return component
        if key in self.borrowed:
            raise FlowError("not_started", f"borrowed {kind}.{name} is closed")
        for dependency in self.edges[key]:
            await self.get(*dependency)
        # BaseComponent serializes its own startup. Other jobs may start unrelated dependencies.
        await component.start()
        self.started[key] = component
        return component

    async def close(self):
        errors = []
        while self.started:
            try:
                _, component = self.started.popitem()
                await component.close()
            except Exception as e:
                errors.append(e)
        if errors:
            raise ExceptionGroup("component close", errors)

    async def inspect(self, req, caller):
        if self.lazy:
            for key in self.configured():
                if req.kind and req.kind != key[0]:
                    continue
                if req.action != "list" and req.name != key[1]:
                    continue
                if caller.allows("manage_components", target=".".join(key)):
                    self._load(key)
        visible = {
            k: o for k, o in self.items.items() if caller.allows("manage_components", target=".".join(k))
        }

        def describe(k):
            obj = visible[k]
            return {"kind": k[0], "name": k[1], "backend": obj.backend, "started": obj.is_started}

        if req.action == "list":
            return [describe(k) for k in visible if not req.kind or k[0] == req.kind]
        k = req.kind, req.name
        if k not in visible:
            raise FlowError("not_found")
        if req.action == "get":
            return dict(describe(k), dependencies=[".".join(d) for d in self.edges[k] if d in visible])
        try:
            if self.lazy:
                await self.get(*k)
            check = visible[k].health if req.action == "health" else visible[k].stats
            return await asyncio.wait_for(check(), 3)
        except Exception:
            return {"status": "unavailable"}
