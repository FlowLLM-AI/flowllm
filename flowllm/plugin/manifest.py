from importlib.metadata import version

from packaging.requirements import Requirement

from ..config import read_config


def manifest(entry):
    path = entry.module.replace(".", "/") + "/plugin.yaml"
    config = read_config(entry.dist.locate_file(path))
    if config.get("api_version") != 1:
        raise ValueError("plugin requires api_version=1")
    for dep in config.get("requires", []):
        req = Requirement(dep)
        if req.marker is not None and not req.marker.evaluate():
            continue
        if version(req.name) not in req.specifier:
            raise ValueError(f"plugin needs {req}")
    return config
