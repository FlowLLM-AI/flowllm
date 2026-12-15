from copy import deepcopy
from importlib.resources import files
from pathlib import Path

import yaml

from ..builtin.config import DEFAULT, MANAGED, OPERATIONS
from ..schema import ApplicationConfig


def merge(base, override):
    result = deepcopy(base)
    for k, v in override.items():
        result[k] = (
            merge(result[k], v) if isinstance(v, dict) and isinstance(result.get(k), dict) else deepcopy(v)
        )
    return result


def resource(ref):
    module, name = ref.split(":", 1)
    return yaml.safe_load(files(module).joinpath(name).read_text(encoding="utf-8")) or {}


def read_config(filename):
    return yaml.safe_load(Path(filename).read_text(encoding="utf-8")) or {}


def base_config(spec, overrides, managed):
    defaults = resource(spec.defaults) if spec.defaults else {}
    values = merge(defaults, overrides)
    config = resource(DEFAULT)
    for preset in values.get("presets", []):
        if preset == "operations":
            config = merge(config, resource(OPERATIONS))
        elif preset in spec.presets:
            config = merge(config, resource(spec.presets[preset]))
        else:
            raise ValueError(f"unknown preset: {preset}")
    if managed:
        config = merge(config, resource(MANAGED))
    return merge(config, defaults)


def assemble(spec, overrides, managed, plugins):
    config = base_config(spec, overrides, managed)
    for name in overrides.get("plugins", config.get("plugins", [])):
        extra = plugins.activate(name)
        if config.get("jobs", {}).keys() & extra.get("jobs", {}).keys():
            raise ValueError(f"duplicate job from plugin {name}")
        for kind, entries in extra.get("components", {}).items():
            if config.get("components", {}).get(kind, {}).keys() & entries.keys():
                raise ValueError(f"duplicate component from plugin {name}")
        config = merge(config, extra)
    result = merge(config, overrides)
    if not managed:
        # Deployment files may also configure visibility for the two daemon jobs.
        managed_names = {"manage_task", "manage_service"}
        for name in managed_names:
            job = result["jobs"].get(name)
            if isinstance(job, dict) and job.keys() <= {"enable_serve", "requires_auth", "enabled"}:
                del result["jobs"][name]
        service = result["service"]
        for transport in (service, service.get("mcp") if isinstance(service, dict) else None):
            if isinstance(transport, dict) and isinstance(transport.get("jobs"), list):
                transport["jobs"] = [
                    n for n in transport["jobs"] if n not in managed_names or n in result["jobs"]
                ]
    return ApplicationConfig.model_validate(result)
