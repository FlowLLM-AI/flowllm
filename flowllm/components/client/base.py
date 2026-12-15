from ...core import BaseComponent


class BaseClient(BaseComponent):
    component_type = "client"

    async def call(self, job, **params):
        raise NotImplementedError

    async def list_actions(self):
        raise NotImplementedError
