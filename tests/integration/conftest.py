"""Launch a real application in a temporary directory on an ephemeral port."""

import json
import os
import subprocess
import sysconfig
import time
from contextlib import contextmanager
from pathlib import Path

import httpx
import pytest


@pytest.fixture
def serve(tmp_path, unused_tcp_port):
    @contextmanager
    def start(name, *options, token="test-token", server_token_env=None):
        url = f"http://127.0.0.1:{unused_tcp_port}"
        env = dict(os.environ, FLOWLLM_TOKEN="other-app", FLOWDEMO_TOKEN="other-app")
        env[f"{name.upper()}_TOKEN"] = token
        env[f"{name.upper()}_URL"] = url
        command = Path(sysconfig.get_path("scripts")) / name

        def cli(*args):
            output = subprocess.check_output([command, *args, "--json"], env=env, cwd=tmp_path, timeout=15)
            return json.loads(output)

        # An explicit server override must not change how a separate CLI finds its token.
        server = env.copy()
        if server_token_env:
            server[server_token_env] = server.pop(f"{name.upper()}_TOKEN")
            options = (*options, f"service.token_env={server_token_env}")
        process = subprocess.Popen(
            [command, "start", f"service.port={unused_tcp_port}", *options], env=server, cwd=tmp_path
        )
        try:
            with httpx.Client(
                base_url=url, headers={"Authorization": f"Bearer {token}"}, trust_env=False
            ) as http:
                deadline = time.monotonic() + 30
                while time.monotonic() < deadline:
                    assert process.poll() is None, "daemon exited unexpectedly"
                    try:
                        if http.post("/jobs/health_check").raise_for_status().json()["answer"]["ready"]:
                            break
                    except httpx.TransportError:
                        pass
                    time.sleep(0.1)
                else:
                    pytest.fail("daemon did not become ready")
                yield http, cli
        finally:
            if process.poll() is None:
                process.terminate()
            process.wait(timeout=20)

    return start
