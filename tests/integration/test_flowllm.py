import asyncio

import pytest
from fastmcp import Client


@pytest.mark.parametrize("expose", [False, True])
def test_machine_visibility_across_interfaces(serve, expose):
    token = "flowllm-test"
    options = ["jobs.machine.machine_status.expose=true"] if expose else []
    with serve("flowllm", *options, token=token) as (http, cli):
        assert http.post("/jobs/version", headers={"Authorization": "Bearer other-app"}).status_code == 401
        response = http.post("/jobs/machine_status", json={"sections": ["system"]})
        assert response.status_code == (200 if expose else 404)
        if expose:
            assert response.json()["answer"]["sections"]["system"]["status"] == "ok"
            assert cli("machine_status", 'sections=["system"]')["answer"]["status"] == "ok"
            assert cli("run", *options, "machine_status", 'sections=["system"]')["success"]

        async def check_mcp():
            async with Client(str(http.base_url.join("/mcp")), auth=token) as client:
                tools = {tool.name for tool in await client.list_tools()}
                assert ("machine_status" in tools) == expose
                if expose:
                    result = await client.call_tool("machine_status", {"sections": ["system"]})
                    assert result.structured_content is not None
                    assert result.structured_content["answer"]["status"] == "ok"

        asyncio.run(check_mcp())
