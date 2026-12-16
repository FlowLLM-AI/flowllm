"""A daemon-owned task must keep running while the worker is replaced."""

import asyncio
from pathlib import Path

from fastmcp import Client


async def check_mcp(url):
    async with Client(url, auth="test-only") as client:
        tools = {tool.name for tool in await client.list_tools()}
        assert tools == {"ops.version", "ops.manage_task", "ops.help"}
        result = await client.call_tool("ops.manage_task", {"action": "types"})
        assert result.structured_content is not None
        assert result.structured_content["answer"][0]["name"] == "counter"


def test_same_task_survives_worker_restart(serve, tmp_path):
    entrypoint = "from sample_app import Sample; from flowllm import run_cli; run_cli(Sample)"
    jobs = {
        "manage_task": {"enable_serve": True},
        "manage_jobs": {"enable_serve": True},
        "manage_service": {"enable_serve": True},
        "ping": {"enable_serve": True, "steps": [{"backend": "version_step"}]},
        "tick": {"backend": "cron", "cron": "0 0 * * *", "cron_steps": [{"backend": "version_step"}]},
        "submit_counter": {
            "enable_serve": True,
            "requires_auth": True,
            "steps": [{"backend": "submit_counter", "daemon_client": "default"}],
        },
    }
    mcp = {"prefix": "ops.", "jobs": ["help", "version", "manage_task", "manage_service"]}
    with serve(
        Path(__file__).parent,
        entrypoint,
        token="test-only",
        presets=["operations"],
        service={"mcp": mcp},
        daemon={"max_running": 1, "max_queued": 1},
        jobs=jobs,
    ) as (http, cli, wait_for):

        def call(job, **args):
            reply = http.post("/" + job, json=args).json()
            assert reply["success"], reply
            return reply["answer"]

        def ready(old=None):
            status = call("manage_service", action="status")
            return status if status["ready"] and status["worker_id"] != old else None

        worker = wait_for(ready)["worker_id"]
        assert http.post("/version", headers={"Authorization": "Bearer wrong"}).status_code == 401
        asyncio.run(check_mcp(str(http.base_url.join("/mcp"))))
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
        assert http.post("/manage_task", json=third).status_code == 429
        assert http.post("/manage_task", json={**submit, "request_key": "two"}).status_code == 409
        assert call("manage_task", action="stop", task_id=queued["task_id"])["state"] == "cancelled"

        def control(action, key):
            return call("manage_service", action=action, expected_worker_id=worker, request_key=key)

        control("drain", "d")
        assert http.post("/ping").status_code == 503
        assert http.post("/manage_task", json=third).status_code == 503
        control("resume", "resume")
        control("drain", "d")
        assert call("ping") == "1.0"

        restart = control("restart", "r")
        second = wait_for(lambda: ready(worker))
        assert second["worker_id"] == restart["worker_id"]
        status = call("manage_service", action="status", restart_id=restart["restart_id"])
        assert status["restart"]["state"] == "ready"
        assert control("restart", "r")["restart_id"] == restart["restart_id"]
        stale = {"action": "restart", "request_key": "stale", "expected_worker_id": worker}
        assert http.post("/manage_service", json=stale).status_code == 409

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
        assert (tmp_path / ".sample/daemon/state.db").is_file()
        assert list(tmp_path.glob(f"logs/sample-*/tasks/{tid}.log"))
