"""Run each CLI and daemon in the same temporary workspace."""

import json
import os
import subprocess
import sys
import time
from contextlib import contextmanager
from pathlib import Path

import httpx
import pytest
import yaml

import flowllm


@pytest.fixture
def serve(tmp_path, unused_tcp_port):
    @contextmanager
    def start(root, entrypoint, *, token=None, start_args=(), **config):
        url = f"http://127.0.0.1:{unused_tcp_port}"
        paths = os.pathsep.join([str(root), str(Path(flowllm.__file__).parents[1])])
        env = dict(os.environ, FLOWLLM_URL=url, PYTHONPATH=paths)
        env.pop("FLOWLLM_TOKEN", None)
        headers = {}
        if token:
            env["FLOWLLM_TOKEN"] = token
            headers["Authorization"] = f"Bearer {token}"
        config.setdefault("service", {})["port"] = unused_tcp_port
        (tmp_path / "app.yaml").write_text(yaml.safe_dump(config))
        command = [sys.executable, "-c", entrypoint]

        def cli(*args):
            output = subprocess.check_output(
                [*command, *args, "--config", "app.yaml"], env=env, cwd=tmp_path, timeout=15
            )
            return json.loads(output)

        def wait_for(check):
            until = time.monotonic() + 30
            while time.monotonic() < until:
                assert process.poll() is None, "daemon exited unexpectedly"
                try:
                    if value := check():
                        return value
                except httpx.TransportError:
                    pass
                time.sleep(0.1)
            raise AssertionError("timed out waiting for " + check.__name__)

        process = subprocess.Popen(
            [*command, "start", "--config", "app.yaml", *start_args], env=env, cwd=tmp_path
        )
        try:
            with httpx.Client(base_url=url, headers=headers, trust_env=False) as http:
                wait_for(lambda: http.post("/jobs/health_check").json()["answer"]["ready"])
                yield http, cli, wait_for
        finally:
            if process.poll() is None:
                process.terminate()
            process.wait(timeout=20)

    return start
