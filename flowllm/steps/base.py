from functools import partial

from ..core.dependencies import refs


class BaseStep:
    input_model = None

    def __init__(self, context, **kwargs):
        self.context = context
        for k, v in kwargs.items():
            setattr(self, k, v)

    @classmethod
    def prepare(cls, app, path, **config):
        for attr, ref in refs(cls).items():
            config[attr] = app.graph.resolve(
                ref.kind, config.get(attr), ref.base_cls, ref.optional, f"{path}.{attr}"
            )
        return partial(cls, **config)

    async def execute(self):
        raise NotImplementedError
