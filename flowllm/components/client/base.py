from ...core import BaseComponent
from ...schema import Response


class BaseClient(BaseComponent):
    component_type = "client"

    async def call(self, job: str, **params) -> Response | dict | None:
        raise NotImplementedError

    async def list_actions(self) -> list[dict] | list[str]:
        raise NotImplementedError
