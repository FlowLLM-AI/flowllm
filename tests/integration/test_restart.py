import asyncio
import json
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

import httpx
import yaml
from fastmcp import Client

import flowllm


def wait_for(check, timeout=30):
    until = time.monotonic() + timeout
    while time.monotonic() < until:
        try:
            value = check()
            if value:
                return value
        except httpx.TransportError:
            pass
        time.sleep(0.1)
    raise AssertionError("timed out waiting for " + check.__name__)


def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


async def check_mcp(url):
    async with Client(url, auth="test-only") as client:
        tools = {tool.name for tool in await client.list_tools()}
        assert tools == {"ops.version", "ops.manage_task", "ops.help"}
        reply = await client.call_tool("ops.version", {})
        assert not reply.is_error
        help_result = await client.call_tool("ops.help", {"name": "manage_task"})
        assert help_result.structured_content is not None
        assert help_result.structured_content["answer"][0]["name"] == "manage_task"
        types = await client.call_tool("ops.manage_task", {"action": "types"})
        assert types.structured_content is not None
        assert types.structured_content["answer"][0]["name"] == "counter"


def test_same_task_survives_worker_restart(tmp_path):
    paths = [str(Path(__file__).parent), str(Path(flowllm.__file__).parents[1])]
    entrypoint = ["-c", "from sample_app import Sample; from flowllm import run_cli; run_cli(Sample)"]
    port = free_port()
    presets = ["operations"]
    overrides = {"daemon": {"max_running": 1, "max_queued": 1}}
    jobs: dict[str, dict] = {
        name: {"enable_serve": True}
        for name in ("manage_task", "manage_jobs", "manage_service", "machine_status")
    }
    guide = Path(__file__).parents[2] / "docs/en/guides/03-tasks.md"
    jobs.update(yaml.safe_load(guide.read_text().split("```yaml\n")[1].split("```")[0])["jobs"])
    jobs["greet"] = {"steps": [{"backend": "greet"}], "enable_serve": True}
    jobs["tick"] = {"backend": "cron", "cron": "0 0 * * *", "cron_steps": [{"backend": "version_step"}]}
    mcp = {"prefix": "ops.", "jobs": ["help", "version", "manage_task", "manage_service"]}
    config = {"presets": presets, "service": {"port": port, "mcp": mcp}, "jobs": jobs, **overrides}
    (tmp_path / "test.yaml").write_text(yaml.safe_dump(config))
    env = dict(os.environ, FLOWLLM_TOKEN="test-only", PYTHONPATH=os.pathsep.join(paths))

    def cli(*args):
        output = subprocess.check_output(
            [sys.executable, *entrypoint, *args, "config=test.yaml"], env=env, cwd=tmp_path
        )
        return json.loads(output)

    skill = cli("start", "job=build_skill", "--output", "skills/sample/SKILL.md")
    assert "sample submit_counter" in (tmp_path / skill["answer"]).read_text()
    process = subprocess.Popen(
        [sys.executable, *entrypoint, "start", "config=test.yaml"],
        env=env,
        cwd=tmp_path,
    )
    with httpx.Client(
        base_url=f"http://127.0.0.1:{port}", headers={"Authorization": "Bearer test-only"}, trust_env=False
    ) as client:

        def call(job, **args):
            assert process.poll() is None
            reply = client.post("/" + job, json=args).json()
            assert reply["success"], reply
            return reply["answer"]

        try:

            def ready(old=None):
                s = call("manage_service", action="status")
                return s if s["ready"] and s["worker_id"] != old else None

            worker = wait_for(ready)["worker_id"]
            assert client.post("/version", headers={"Authorization": "Bearer wrong"}).status_code == 401
            first_page = cli("manage_jobs", "action=list", "limit=2")["answer"]
            second_page = cli("manage_jobs", "action=list", "limit=2", "cursor=" + first_page["next_cursor"])[
                "answer"
            ]
            assert len(second_page["items"]) == 2
            assert first_page["items"] != second_page["items"]
            asyncio.run(check_mcp(f"http://127.0.0.1:{port}/mcp"))
            call("manage_jobs", action="pause", name="tick", expected_worker_id=worker)

            def submit():
                return call("manage_task", action="submit", name="counter", args={}, request_key="one")

            tid = submit()["task_id"]
            assert submit()["reused"]

            def running():
                t = call("manage_task", action="get", task_id=tid)
                return t if t["progress"] else None

            first = wait_for(running)

            def logs_ready():
                lines = call("manage_task", action="logs", task_id=tid)["items"]
                return "@flow: ordinary log text" in lines and "native output without a newline" in lines

            wait_for(logs_ready)
            queued = call(
                "manage_task", action="submit", name="counter", args={"steps": 1}, request_key="two"
            )
            assert call("manage_task", action="get", task_id=queued["task_id"])["state"] == "queued"
            submit_args = {"action": "submit", "name": "counter", "args": {}}
            assert (
                client.post("/manage_task", json={**submit_args, "request_key": "three"}).status_code == 429
            )
            assert client.post("/manage_task", json={**submit_args, "request_key": "two"}).status_code == 409
            assert call("manage_task", action="stop", task_id=queued["task_id"])["state"] == "cancelled"
            maintenance = {"expected_worker_id": worker, "request_key": "drain"}
            call("manage_service", action="drain", **maintenance)
            assert client.post("/greet", json={"name": "user"}).status_code == 503
            assert (
                client.post("/manage_task", json={**submit_args, "request_key": "three"}).status_code == 503
            )
            call("manage_service", action="resume", expected_worker_id=worker, request_key="resume")
            call("manage_service", action="drain", **maintenance)
            assert call("greet", name="user") == "Hello, user!"
            restart = call("manage_service", action="restart", request_key="r", expected_worker_id=worker)
            second = wait_for(lambda: ready(worker))
            assert second["worker_id"] != worker
            assert (
                call("manage_service", action="status", restart_id=restart["restart_id"])["restart"]["state"]
                == "ready"
            )
            replay = call("manage_service", action="restart", request_key="r", expected_worker_id=worker)
            assert replay["restart_id"] == restart["restart_id"]
            assert (
                client.post(
                    "/manage_service",
                    json={"action": "restart", "request_key": "stale", "expected_worker_id": worker},
                ).status_code
                == 409
            )
            task = wait_for(running)
            assert task["pid"] == first["pid"]
            assert task["progress"]["step"] > first["progress"]["step"]
            assert call("manage_jobs", action="get", name="tick")["state"] == "paused"
            call("manage_task", action="stop", task_id=tid)
            wait_for(lambda: call("manage_task", action="get", task_id=tid)["state"] == "cancelled")
            submission = cli("submit_counter", "request_key=short")
            short = submission["answer"]
            assert submission["metadata"]["task_ids"] == [short["task_id"]]

            def completed():
                t = call("manage_task", action="get", task_id=short["task_id"])
                return t if t["state"] == "succeeded" else None

            assert wait_for(completed)["result"] == {"done": True}
            assert (tmp_path / ".sample/daemon/state.db").is_file()
            assert list(tmp_path.glob(f"logs/sample-*/tasks/{tid}.log"))
        finally:
            if process.poll() is None:
                process.terminate()
            process.wait(timeout=20)
