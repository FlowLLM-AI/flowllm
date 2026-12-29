"""Load the greeting application only when a caller requests it."""


def __getattr__(name: str):
    if name == "FlowDemo":
        from .core import FlowDemo

        return FlowDemo
    raise AttributeError(name)


def __dir__() -> list[str]:
    import flowdemo

    return sorted(vars(flowdemo).keys() | set(flowdemo.__all__))
