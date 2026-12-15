from importlib.metadata import entry_points


def discover():
    result = {}
    for entry in entry_points(group="flowllm.plugins"):
        if entry.name in result:
            raise ValueError(f"duplicate plugin {entry.name}")
        result[entry.name] = entry
    return result
