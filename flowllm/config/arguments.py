import json


def parse(values):
    root = {}
    for arg in values:
        k, sep, v = arg.partition("=")
        if not sep or not k:
            raise ValueError(f"expected name=value: {k}")
        node = root
        *parents, key = k.split(".")
        for name in parents:
            node = node.setdefault(name, {})
        try:
            node[key] = json.loads(v)
        except ValueError:
            node[key] = v
    return root
