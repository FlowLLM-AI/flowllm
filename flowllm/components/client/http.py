import os

import httpx

from ...schema import Response
from .base import BaseClient


class HttpClient(BaseClient):
    async def _start(self):
        token = os.environ.get(self.settings.get("token_env", "FLOWLLM_TOKEN"))
        self.client = httpx.AsyncClient(
            base_url=self.settings["url"],
            headers={"Authorization": "Bearer " + token} if token else {},
            timeout=60,
        )

    async def _close(self):
        if hasattr(self, "client"):
            await self.client.aclose()

    async def call(self, job, **params):
        return Response.model_validate((await self.client.post("/" + job, json=params)).json())

    async def list_actions(self):
        return (await self.call("help")).answer
