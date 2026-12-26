"""A daemon-owned task must keep running while the worker is replaced."""

import asyncio
from pathlib import Path

from fastmcp import Client


async def check_mcp(url):
    async with Client(url, auth="test-only") as client:
        tools = {tool.name for tool in await client.list_tools()}
        assert tools == {
            "ops.version",
            "ops.help",
            "ops.health_check",
            "ops.build_skill",
            "ops.manage_task",
            "ops.manage_service",
            "ops.manage_jobs",
            "ops.ping",
            "ops.submit_counter",
        }
        guide = await client.call_tool("ops.build_skill", {})
        assert guide.structured_content is not None
        assert "`manage_service` → `ops.manage_service`" in guide.structured_content["answer"]
        result = await client.call_tool("ops.manage_task", {"action": "types"})
        assert result.structured_content is not None
        assert result.structured_content["answer"][0]["name"] == "counter"

    async with Client(url, auth="reader-only") as client:
        tools = {tool.name: tool for tool in await client.list_tools()}
        assert set(tools) == {"ops.build_skill", "ops.manage_jobs"}
        assert tools["ops.manage_jobs"].input_schema["properties"]["action"]["enum"] == ["list"]
        guide = await client.call_tool("ops.build_skill", {})
        assert guide.structured_content is not None
        doc = guide.structured_content["answer"]
        assert "ops.manage_jobs" in doc
        assert "action=list" in doc
        assert "manage_service" not in doc
        assert "action=restart" not in doc
        assert (await client.call_tool("ops.manage_jobs", {"action": "list"})).structured_content
        denied = await client.call_tool("ops.manage_service", {"action": "status"}, raise_on_error=False)
        assert denied.is_error


async def restart_mcp(url, worker):
    async with Client(url, auth="test-only") as client:
        name = "ops.manage_service"
        status = await client.call_tool(name, {"action": "status"})
        assert status.structured_content is not None
        assert status.structured_content["answer"]["worker_id"] == worker
        stale = await client.call_tool(
            name,
            {"action": "restart", "expected_worker_id": "previous", "request_key": "wrong"},
            raise_on_error=False,
        )
        assert stale.is_error
        assert stale.structured_content is not None
        assert stale.structured_content["metadata"]["error"]["code"] == "stale_worker"
        receipt = await client.call_tool(
            name, {"action": "restart", "expected_worker_id": worker, "request_key": "r"}
        )
        assert receipt.structured_content is not None
        assert receipt.structured_content["answer"]["state"] == "reserved"
        return receipt.structured_content["answer"]


def test_same_task_survives_worker_restart(serve, tmp_path, monkeypatch):
    monkeypatch.setenv("SAMPLE_DATA_TOKEN", "data-only")
    monkeypatch.setenv("SAMPLE_OTHER_TOKEN", "not-for-task")
    monkeypatch.setenv("READER_TOKEN", "reader-only")
    monkeypatch.setenv("FLOWLLM_WEB_PASSWORD", "not-for-task")
    entrypoint = "from sample_app import Sample; from flowllm import run_cli; run_cli(Sample)"
    jobs = {
        "manage_task": {"expose": True},
        "manage_jobs": {"expose": True},
        "manage_service": {"expose": True},
        "ping": {"steps": [{"backend": "version_step"}]},
        "tick": {"expose": False, "steps": [{"backend": "version_step"}]},
        "submit_counter": {
            "tasks": ["counter"],
            "effect": "submit",
            "steps": [{"backend": "submit_counter"}],
        },
    }
    mcp = {"prefix": "ops."}
    with serve(
        Path(__file__).parent,
        entrypoint,
        token="test-only",
        app={"check_resources": True},
        access={
            "tokens": {"READER_TOKEN": "reader"},
            "roles": {"reader": {"jobs": {"build_skill": {}, "manage_jobs": {"actions": ["list"]}}}},
        },
        components={"probe": {"default": {"backend": "probe"}}},
        schedules={"daily": {"job": "tick", "cron": "0 0 * * *"}},
        presets=["operations"],
        service={"mcp": mcp},
        daemon={"max_running": 1, "max_queued": 1},
        jobs=jobs,
    ) as (http, cli, wait_for):

        def call(job, **args):
            reply = http.post("/jobs/" + job, json=args).json()
            assert reply["success"], reply
            return reply["answer"]

        def ready(old=None):
            status = call("manage_service", action="status")
            return status if status["ready"] and status["worker_id"] != old else None

        worker = wait_for(ready)["worker_id"]
        assert http.post("/jobs/version", headers={"Authorization": "Bearer wrong"}).status_code == 401
        asyncio.run(check_mcp(str(http.base_url.join("/mcp"))))
        assert cli("manage_service", "action=status")["answer"]["worker_id"] == worker
        denied = http.post("/jobs/manage_service", headers={"Authorization": "Bearer reader-only"})
        assert denied.status_code == 404
        call("manage_jobs", action="pause", name="tick", expected_worker_id=worker)

        submit = {"action": "submit", "name": "counter", "args": {}}
        tid = call("manage_task", **submit, request_key="one")["task_id"]
        replay = call("manage_task", **submit, request_key="one")
        assert replay["reused"]
        assert replay["task_id"] == tid

        def running():
            task = call("manage_task", action="get", task_id=tid)
            return task if task["progress"] else None

        first = wait_for(running)

        def logs_ready():
            lines = call("manage_task", action="logs", task_id=tid)["items"]
            return "@flow: ordinary log text" in lines and "native output without a newline" in lines

        wait_for(logs_ready)
        queued = call("manage_task", action="submit", name="counter", args={"steps": 1}, request_key="two")
        assert call("manage_task", action="get", task_id=queued["task_id"])["state"] == "queued"
        third = {**submit, "request_key": "three"}
        assert http.post("/jobs/manage_task", json=third).status_code == 429
        assert http.post("/jobs/manage_task", json={**submit, "request_key": "two"}).status_code == 409
        assert call("manage_task", action="stop", task_id=queued["task_id"])["state"] == "cancelled"

        def control(action, key):
            return call("manage_service", action=action, expected_worker_id=worker, request_key=key)

        control("drain", "d")
        assert http.post("/jobs/ping").status_code == 503
        assert http.post("/jobs/manage_task", json=third).status_code == 503
        control("resume", "resume")
        control("drain", "d")
        assert call("ping") == "1.0"

        # The active service retains its original plan across worker replacements.
        (tmp_path / "app.yaml").write_text("app: {check_resources: false}\n")
        restart = asyncio.run(restart_mcp(str(http.base_url.join("/mcp")), worker))
        second = wait_for(lambda: ready(worker))
        assert second["worker_id"] == restart["worker_id"]
        status = call("manage_service", action="status", restart_id=restart["restart_id"])
        assert status["restart"]["state"] == "ready"
        assert control("restart", "r")["restart_id"] == restart["restart_id"]
        stale = {"action": "restart", "request_key": "stale", "expected_worker_id": worker}
        assert http.post("/jobs/manage_service", json=stale).status_code == 409

        task = wait_for(running)
        assert task["pid"] == first["pid"]
        assert task["progress"]["step"] > first["progress"]["step"]
        assert call("manage_jobs", action="get", name="tick")["state"] == "paused"
        call("manage_task", action="stop", task_id=tid)
        wait_for(lambda: call("manage_task", action="get", task_id=tid)["state"] == "cancelled")

        submission = cli("submit_counter", "request_key=short")
        short_id = submission["answer"]["task_id"]
        assert submission["metadata"]["task_ids"] == [short_id]

        def completed():
            task = call("manage_task", action="get", task_id=short_id)
            return task if task["state"] == "succeeded" else None

        assert wait_for(completed)["result"] == {"done": True}
        assert (tmp_path / ".sample/tasks/counter" / short_id / "marker").read_text() == "closed"
        assert list(tmp_path.glob(".sample/daemon/sample-*/state.db"))
        assert list(tmp_path.glob(f".sample/logs/sample-*/tasks/{tid}.log"))
