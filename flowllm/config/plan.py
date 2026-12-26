"""Compile a deployment once. Children bind the serialized plan without reading YAML."""

import json
import re
from dataclasses import dataclass
from hashlib import sha256
from importlib.resources import files
from pathlib import Path
from types import SimpleNamespace

from pydantic import ValidationError

from .. import builtin
from .._version import __version__
from ..builtin.config import DEFAULT, MANAGED, OPERATIONS
from ..core.access.policy import MANAGEMENT, Caller, visible
from ..core.access.validation import validate_access
from ..core.dependencies import validate_graph
from ..core.paths import Paths
from ..core.registry import Registry
from ..plugin import PluginManager
from ..schema import ApplicationConfig, FlowError
from .loader import layers, merge, resource


def web_root(spec, cfg, launch):
    web = cfg.service.web
    if not web.enabled:
        return None
    if web.static_dir:
        root = launch / Path(web.static_dir).expanduser()
    elif spec.web_assets:
        package, name = spec.web_assets.split(":", 1)
        root = Path(str(files(package).joinpath(name)))
    else:
        raise ValueError("service.web requires web_assets or static_dir")
    root = root.resolve()
    index = (root / "index.html").resolve()
    if not index.is_relative_to(root) or not index.is_file():
        raise ValueError("service.web: build the frontend first (missing index.html)")
    return root


def preflight(cfg, registry, borrowed):
    validate_graph(cfg, registry, borrowed)
    app = SimpleNamespace(config=cfg, registry=registry)
    jobs = {}
    mcp = Caller(protocol="mcp")
    for name, job in cfg.jobs.items():
        jobs[name] = registry.get("job", job.mode)(app, name, job)
        for task in job.tasks:
            registry.get("task", task)
        if visible(app, mcp, jobs[name]):
            cfg.service.mcp.tool_name(name)
    validate_access(cfg, jobs, registry)
    for name, schedule in cfg.schedules.items():
        role = schedule.role
        if role is not None and role not in cfg.access.roles:
            raise ValueError(f"schedules.{name}.role: unknown role")
        caller = Caller("scheduler", cfg.access.roles[role].jobs if role else None)
        for key, params in [(schedule.job, schedule.params), (schedule.init_job, {})]:
            if key is None:
                continue
            if (
                key not in jobs
                or not visible(app, caller, jobs[key])
                or jobs[key].config.mode != "json"
                or key in MANAGEMENT
            ):
                raise ValueError(f"schedules.{name}: unavailable job {key}")
            try:
                jobs[key].prepare_call(params, caller)
            except FlowError as exc:
                raise ValueError(f"schedules.{name}.params: {exc.code}") from None
    for name, cls in registry.backends("task").items():
        if not re.fullmatch(r"[\w-]+", name) or any(type(n) is not int or n < 0 for n in (cls.cpu, cls.gpu)):
            raise ValueError(f"invalid task declaration {name}")


def register_modules(cls, profile):
    modules = (*cls.modules, *(profile.modules if profile else ()))
    registry = Registry(*builtin.modules(), *modules)
    return registry, PluginManager(registry), [m.__name__ for m in modules]


def versions(cls, modules, plugins):
    return {
        "framework": __version__,
        "application": cls.spec.app_name,
        "version": cls.spec.version,
        "modules": modules,
        "plugins": {n: p["version"] for n, p in plugins.loaded.items()},
    }


@dataclass(frozen=True)
class RuntimePlan:
    payload: str
    registry: Registry
    plugins: PluginManager
    paths: Paths

    @property
    def config(self):
        return ApplicationConfig.model_validate(json.loads(self.payload)["config"])

    @classmethod
    def restore(cls, application, payload):
        data = json.loads(payload)
        cfg = ApplicationConfig.model_validate(data["config"])
        if cfg.profile and cfg.profile not in application.profiles:
            raise FlowError("version_unavailable")
        profile = application.profiles.get(cfg.profile)
        registry, plugins, modules = register_modules(application, profile)
        for name in cfg.plugins:
            plugins.activate(name, binding=data["bindings"][name])
        if versions(application, modules, plugins) != data["versions"]:
            raise FlowError("version_unavailable")
        registry.freeze()
        return cls(
            payload,
            registry,
            plugins,
            Paths.resolve(application.spec.app_name, cfg.workspace, data["launch"]),
        )

    def snapshot(self, task):
        data = json.loads(self.payload)
        cfg = data["config"]
        computation = {key: cfg[key] for key in ("profile", "app", "components")}
        computation["workspace"] = [cfg["workspace"][k] for k in ("root", "resource_dir")]
        content = json.dumps([task, data["versions"], computation], sort_keys=True)
        return sha256(content.encode()).hexdigest()

    def explain(self, role=None, path=None):
        data = json.loads(self.payload)
        cfg = self.config
        if role is not None and role not in cfg.access.roles:
            raise ValueError("unknown role")
        rules = cfg.access.roles[role].jobs if role else None
        app = SimpleNamespace(config=cfg, registry=self.registry)
        jobs = [self.registry.get("job", j.mode)(app, n, j) for n, j in cfg.jobs.items()]
        result = {
            "profile": cfg.profile,
            "instance": self.paths.instance,
            "versions": data["versions"],
            "schedules": list(cfg.schedules),
        }
        for protocol in ("http", "mcp", "web"):
            if protocol == "web" and (not cfg.service.web.enabled or role != cfg.service.web.role):
                continue
            caller = Caller("inspect", rules, protocol)
            result[protocol] = [j.name for j in jobs if visible(app, caller, j)]
        if path:
            sources = data["sources"]
            labels = sorted({v for k, v in sources.items() if k == path or k.startswith(path + ".")})
            if not labels:
                key = path
                while key and key not in sources:
                    key = key.rpartition(".")[0]
                labels = [sources.get(key, "schema default")]
            result["source"] = labels[0] if len(labels) == 1 else labels
        return result


def compile_plan(cls, config, managed, *, launch=None, borrowed=None, overrides=None, source="deployment"):
    overrides = overrides or {}
    profile, parts = layers(cls, merge(config, overrides))
    selection = parts[-2][1] | parts[-1][1] | config | overrides
    registry, plugins, modules = register_modules(cls, profile)
    defaults = resource(DEFAULT)
    selection = defaults | selection
    base = [("framework", defaults)]
    if managed:
        base.append(("managed", resource(MANAGED)))
    if "operations" in selection.get("presets", []):
        base.append(("operations", resource(OPERATIONS)))
    base.extend((f"plugin:{name}", plugins.activate(name)) for name in selection.get("plugins", []))
    registry.freeze()
    merged, sources = {}, {}

    def mark(data, prefix, label):
        for k, v in data.items():
            key = f"{prefix}.{k}" if prefix else str(k)
            if not isinstance(v, dict) or prefix == "access.roles" or key == "access.tokens":
                for old in tuple(sources):
                    if old.startswith(key + "."):
                        del sources[old]
                sources[key] = label
            if isinstance(v, dict):
                mark(v, key, label)

    for label, part in [*base, *parts, (source, config), ("CLI", overrides)]:
        if label.startswith(("plugin:", "preset:")) or label in ("application", "profile"):
            for name, job in part.get("jobs", {}).items():
                if name in merged.get("jobs", {}) and ("steps" in job or label.startswith("plugin:")):
                    raise ValueError(f"duplicate job {name} in {label}")
            for kind, group in part.get("components", {}).items():
                for name, binding in group.items():
                    if name in merged.get("components", {}).get(kind, {}) and (
                        "backend" in binding or label.startswith("plugin:")
                    ):
                        raise ValueError(f"duplicate component {kind}.{name} in {label}")
        mark(part, "", label)
        merged = merge(merged, part)
    cfg = ApplicationConfig.model_validate(merged)
    try:
        settings = cls.app_settings(cfg)
    except ValidationError as exc:
        error = exc.errors()[0]
        path = ".".join(["app", *map(str, error["loc"])])
        raise ValueError(f"{path}: {error['type']}") from None
    paths = Paths.resolve(cls.spec.app_name, cfg.workspace, launch)
    web_root(cls.spec, cfg, paths.launch)
    if not managed and ("daemon_client" in cfg.components or any(j.tasks for j in cfg.jobs.values())):
        raise ValueError("jobs with tasks require a managed service")
    preflight(cfg, registry, borrowed or {})
    normalized = cfg.model_dump(mode="json")
    normalized["app"] = settings.model_dump(mode="json")
    normalized["workspace"].update(
        root=str(paths.workspace), instance=paths.instance, state_root=str(paths.state_root)
    )
    payload = json.dumps(
        {
            "config": normalized,
            "bindings": plugins.bindings,
            "launch": str(paths.launch),
            "sources": sources,
            "versions": versions(cls, modules, plugins),
        },
        allow_nan=False,
    )
    return RuntimePlan(payload, registry, plugins, paths)
