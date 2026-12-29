import pytest
from fastmcp import Client


@pytest.mark.parametrize("expose", [False, True])
async def test_machine_visibility_across_interfaces(serve, expose):
    token = "flowllm-test"
    options = ["jobs.machine_status.expose=true"] if expose else []
    with serve("flowllm", *options, token=token) as (http, cli):
        assert http.post("/jobs/version", headers={"Authorization": "Bearer other-app"}).status_code == 401
        response = http.post("/jobs/machine_status", json={"sections": ["system"]})
        assert response.status_code == (200 if expose else 404)
        jobs = {item["name"] for item in cli("help")["answer"]}
        assert ("machine_status" in jobs) == expose

        async with Client(str(http.base_url.join("/mcp")), auth=token) as client:
            tools = {tool.name: tool.input_schema for tool in await client.list_tools()}
            assert set(tools) == jobs
            if not expose:
                return
            result = await client.call_tool("machine_status", {"sections": ["system"]})
            assert result.structured_content is not None
            assert result.structured_content["answer"]["status"] == "ok"

        schema = cli("help", "name=machine_status")["answer"]["parameters"]
        assert schema["properties"]["sections"]["uniqueItems"] is True
        assert tools["machine_status"]["properties"] == schema["properties"]
        assert response.json()["answer"]["sections"]["system"]["status"] == "ok"
        assert cli("machine_status", 'sections=["system"]')["answer"]["status"] == "ok"
        assert cli("run", *options, "machine_status", 'sections=["system"]')["success"]
