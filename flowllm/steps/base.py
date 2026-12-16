from copy import deepcopy

from ..core.dependencies import refs


class BaseStep:
    required_job: str | None = None
    input_model = None

    def __init__(self, context, **kwargs):
        self.context = context
        for k, v in kwargs.items():
            setattr(self, k, v)

    @classmethod
    def prepare(cls, app, path, **config):
        components = {
            attr: app.graph.resolve(
                ref.kind, config.pop(attr, None), ref.base_cls, ref.optional, f"{path}.{attr}"
            )
            for attr, ref in refs(cls).items()
        }

        def create(context):
            # Each call owns its settings. Shared components keep their identity.
            return cls(context, **deepcopy(config), **components)

        return create

    async def execute(self):
        raise NotImplementedError
