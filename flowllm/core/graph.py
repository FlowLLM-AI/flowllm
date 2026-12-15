import asyncio

from ..schema import FlowError
from .dependencies import Dependency


class ComponentGraph:
    def __init__(self, app, borrowed):
        self.items = {}
        self.order = []
        self.edges = {}
        self.started = []
        for kind, instances in app.config.components.items():
            for name, params in instances.items():
                key = kind, name
                if name in borrowed.get(kind, {}):
                    continue
                cls = app.registry.get(kind, params.get("backend"))
                obj = cls(name=name, **params)
                obj.app = app
                self.items[key] = obj
        external = set()
        for kind, instances in borrowed.items():
            for name, obj in instances.items():
                if not obj.is_started:
                    raise ValueError(f"borrowed {kind}.{name} must already be running")
                self.items[kind, name] = obj
                external.add((kind, name))

        def resolve(key, stack):
            if key in stack:
                raise ValueError(f"component cycle {[*stack, key]}")
            if key in self.edges:
                return
            obj = self.items[key]
            dependencies = []
            if key not in external:
                for attr, dep in vars(obj).copy().items():
                    if not isinstance(dep, Dependency):
                        continue
                    target = dep.base_cls.component_type, dep.name
                    value = self.resolve(
                        *target, dep.base_cls, dep.optional, f"components.{key[0]}.{key[1]}.{attr}"
                    )
                    if value is not None:
                        resolve(target, [*stack, key])
                        dependencies.append(target)
                    setattr(obj, attr, value)
                self.order.append(key)
            self.edges[key] = dependencies

        for key in self.items:
            resolve(key, [])

    def resolve(self, kind, name, cls, optional, path):
        if optional and not name:
            return None
        obj = self.items.get((kind, name))
        if not isinstance(obj, cls):
            raise ValueError(f"{path}: expected {cls.__name__} at {kind}.{name}")
        return obj

    async def start(self, root=None):
        # Tasks can open just their own component and its dependency tree.
        selected = set()

        def select(key):
            if key not in selected:
                selected.add(key)
                for dep in self.edges[key]:
                    select(dep)

        if root:
            select(root)
        for key in self.order:
            if root and key not in selected:
                continue
            component = self.items[key]
            await component.start()
            self.started.append(component)

    async def close(self):
        errors = []
        while self.started:
            try:
                await self.started.pop().close()
            except Exception as e:
                errors.append(e)
        if errors:
            raise ExceptionGroup("component close", errors)

    async def inspect(self, req, caller):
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
            check = visible[k].health if req.action == "health" else visible[k].stats
            return await asyncio.wait_for(check(), 3)
        except Exception:
            return {"status": "unavailable"}
