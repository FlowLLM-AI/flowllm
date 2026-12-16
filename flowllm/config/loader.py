from copy import deepcopy
from importlib.resources import files
from pathlib import Path

import yaml

from ..builtin.config import DEFAULT, MANAGED, OPERATIONS
from ..schema import ApplicationConfig, FlowError


def merge(base, override):
    result = deepcopy(base)
    for k, v in override.items():
        result[k] = (
            merge(result[k], v) if isinstance(v, dict) and isinstance(result.get(k), dict) else deepcopy(v)
        )
    return result


class _ConfigLoader(yaml.SafeLoader):
    def construct_mapping(self, node, deep=False):
        keys = set()
        for key, _ in node.value:
            if key.tag == "tag:yaml.org,2002:merge":
                continue
            if not isinstance(key, yaml.ScalarNode):
                raise FlowError("invalid_config", f"expected a scalar key at line {key.start_mark.line + 1}")
            value = self.construct_object(key)
            if value in keys:
                raise FlowError("invalid_config", f"duplicate YAML key at line {key.start_mark.line + 1}")
            keys.add(value)
        return super().construct_mapping(node, deep=deep)


def read_config(filename):
    path = filename if hasattr(filename, "read_text") else Path(filename)
    try:
        data = yaml.load(path.read_text(encoding="utf-8"), Loader=_ConfigLoader)
    except FlowError as error:
        raise FlowError(error.code, f"{path}: {error}") from None
    except yaml.YAMLError as error:
        mark = getattr(error, "problem_mark", None)
        where = f" at line {mark.line + 1}" if mark else ""
        raise FlowError("invalid_config", f"{path}: invalid YAML{where}") from None
    if data is not None and not isinstance(data, dict):
        raise FlowError("invalid_config", f"{path}: expected a YAML mapping")
    return data or {}


def resource(ref):
    module, name = ref.split(":", 1)
    return read_config(files(module).joinpath(name))


def base_config(spec, overrides, managed):
    defaults = resource(spec.defaults) if spec.defaults else {}
    config = resource(DEFAULT)
    for preset in (config | defaults | overrides).get("presets", []):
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
        service = result.get("service", {})
        for transport in (service, service.get("mcp") if isinstance(service, dict) else None):
            if isinstance(transport, dict) and isinstance(transport.get("jobs"), list):
                transport["jobs"] = [
                    n for n in transport["jobs"] if n not in managed_names or n in result["jobs"]
                ]
    return ApplicationConfig.model_validate(result)
