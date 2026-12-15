from importlib.metadata import version

import yaml
from packaging.requirements import Requirement


def manifest(entry):
    path = entry.module.replace(".", "/") + "/plugin.yaml"
    config = yaml.safe_load(entry.dist.locate_file(path).read_text())
    if config.get("api_version") != 1:
        raise ValueError("plugin requires api_version=1")
    for dep in config.get("requires", []):
        req = Requirement(dep)
        if req.marker is not None and not req.marker.evaluate():
            continue
        if version(req.name) not in req.specifier:
            raise ValueError(f"plugin needs {req}")
    return config
