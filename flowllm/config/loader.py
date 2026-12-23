from copy import deepcopy
from importlib.resources import files
from pathlib import Path

import yaml

from ..schema import FlowError


def merge(base, override, path=()):
    result = deepcopy(base)
    for k, v in override.items():
        result[k] = (
            merge(result[k], v, (*path, k))
            if path != ("access", "roles")
            and (*path, k) != ("access", "tokens")
            and isinstance(v, dict)
            and isinstance(result.get(k), dict)
            else deepcopy(v)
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


def layers(cls, overrides, *, require_profile=True):
    """Resolve only resources declared by application code. No plugin imports."""
    defaults = resource(cls.spec.defaults) if cls.spec.defaults else {}
    name = overrides.get("profile", defaults.get("profile"))
    if name is None and cls.profiles and require_profile:
        raise ValueError("profile is required")
    if name is not None and name not in cls.profiles:
        raise ValueError(f"unknown profile {name}")
    profile = cls.profiles.get(name)
    selected = resource(profile.defaults) if profile and profile.defaults else {}
    if "profile" in selected:
        raise ValueError("profile defaults cannot select a profile")
    parts = []
    for preset in (defaults | selected | overrides).get("presets", []):
        if preset == "operations":
            continue
        if preset not in cls.spec.presets:
            raise ValueError(f"unknown preset: {preset}")
        data = resource(cls.spec.presets[preset])
        if data.keys() & {"profile", "presets", "plugins"}:
            raise ValueError(f"recursive selection in preset {preset}")
        parts.append((f"preset:{preset}", data))
    return profile, [*parts, ("application", defaults), ("profile", selected)]


def locate(cls, config):
    result = {}
    for _, part in layers(cls, config, require_profile=False)[1]:
        result = merge(result, part)
    return merge(result, config)
