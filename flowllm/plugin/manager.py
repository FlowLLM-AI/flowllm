from functools import cached_property
from importlib import import_module

from ..schema import FlowError
from .discovery import discover
from .manifest import manifest


class PluginManager:
    def __init__(self, registry):
        self.registry = registry
        self.loaded = {}
        self.bindings = {}

    @cached_property
    def entries(self):
        return discover()

    def activate(self, name, *, binding=None):
        entry = self.entries.get(name)
        if entry is None:
            raise ValueError(f"unknown plugin {name}")
        if name in self.loaded:
            raise ValueError(f"duplicate plugin {name}")
        if binding is None:
            cfg = manifest(entry)
        else:
            if entry.dist.version != binding["version"] or entry.module != binding["module"]:
                raise FlowError("version_unavailable")
            cfg = binding["declarations"]
        backends = cfg.get("backends", {})
        if "task" in backends:
            raise ValueError(f"plugin {name}: declare tasks under tasks, not backends.task")
        kinds = {**backends, "task": cfg.get("tasks", {})}
        for kind, items in kinds.items():
            if not isinstance(kind, str) or not kind.strip():
                raise ValueError(f"plugin {name}: invalid backend kind {kind!r}")
            for backend, path in items.items():
                module, obj = path.split(":")
                if not (module == entry.module or module.startswith(entry.module + ".")):
                    raise ValueError("foreign plugin module")
                self.registry.add(backend, getattr(import_module(module), obj), kind=kind)
        defaults = cfg.get("application_defaults", {})
        if set(defaults) - {"jobs", "components"}:
            raise ValueError("plugin can only register jobs and components")
        self.bindings[name] = {
            "module": entry.module,
            "version": entry.dist.version,
            "declarations": {
                "backends": backends,
                "tasks": kinds["task"],
                "application_defaults": {"jobs": dict.fromkeys(defaults.get("jobs", {}))},
            },
        }
        self.loaded[name] = {
            "name": name,
            "version": entry.dist.version,
            "enabled": True,
            "api_version": 1,
            "backends": {k: list(v) for k, v in kinds.items()},
            "jobs": list(defaults.get("jobs", {})),
        }
        return defaults

    def inspect(self, req, caller):
        entries = []
        for name, item in self.loaded.items():
            if caller.allows("manage_plugins", target=name):
                entries.append(dict(item, jobs=[j for j in item["jobs"] if caller.allows(j)]))
        if req.action == "list":
            return entries
        for item in entries:
            if item["name"] == req.name:
                return item
        raise FlowError("not_found")
