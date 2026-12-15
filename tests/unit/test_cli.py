import json
import sys
from functools import partial

import httpx
import pytest

from flowllm import Application, FlowError
from flowllm.daemon import Supervisor
from flowllm.services.cli import cli, run_cli


@pytest.mark.parametrize("job", ["", "null", "0", "false", "[]", "{}"])
async def test_invalid_local_job_never_starts_daemon(job, monkeypatch):
    async def unexpected_start(self):
        pytest.fail("A job argument must never start the daemon")

    monkeypatch.setattr(Supervisor, "run", unexpected_start)
    with pytest.raises(FlowError, match="job"):
        await cli(Application, ["start", "job=" + job])


@pytest.mark.parametrize("body", [{"detail": "not found"}, {"success": False, "metadata": {"error": {}}}])
def test_remote_http_errors_exit_unsuccessfully(body, monkeypatch, capsys):
    transport = httpx.MockTransport(lambda request: httpx.Response(404, json=body))
    monkeypatch.setattr(httpx, "AsyncClient", partial(httpx.AsyncClient, transport=transport))
    monkeypatch.setattr(sys, "argv", ["flowllm", "query"])
    with pytest.raises(SystemExit) as error:
        run_cli(Application)
    assert error.value.code == 1
    captured = capsys.readouterr()
    if "success" in body:
        assert json.loads(captured.out) == body
    else:
        assert "404" in captured.err
