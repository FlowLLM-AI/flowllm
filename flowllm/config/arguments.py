import json


def parse(values):
    root = {}
    for arg in values:
        k, sep, v = arg.partition("=")
        if not sep or not all(k.split(".")):
            raise ValueError(f"expected name=value: {k}")
        node = root
        *parents, key = k.split(".")
        for name in parents:
            node = node.setdefault(name, {})
            if not isinstance(node, dict):
                raise ValueError(f"conflicting argument: {k}")
        if key in node:
            raise ValueError(f"duplicate argument: {k}")
        try:
            node[key] = json.loads(v)
        except ValueError:
            node[key] = v
    return root
