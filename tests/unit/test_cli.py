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


@pytest.mark.parametrize(
    ("arg", "field"), [("service.port=0", "service.port"), ("service.porrt=sample-value", "service.porrt")]
)
def test_validation_location_without_input(arg, field, monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["flowllm", "start", "job=version", arg])
    with pytest.raises(SystemExit):
        run_cli(Application)
    error = capsys.readouterr().err
    assert field in error
    assert "sample-value" not in error


def test_duplicate_config_key_includes_filename_and_line(tmp_path):
    from flowllm.config import read_config

    path = tmp_path / "duplicate.yaml"
    path.write_text("service:\n  port: 8080\n  port: 8090\n")
    with pytest.raises(FlowError, match=r"duplicate\.yaml.*line 3"):
        read_config(path)
    path.write_text("service: &base\n  port: 8080\nexample:\n  <<: *base\n  port: 8090\n")
    assert read_config(path)["example"]["port"] == 8090


async def test_cursor_roundtrip_does_not_change_business_fields(monkeypatch):
    def echo(request):
        return httpx.Response(200, json=json.loads(request.content))

    monkeypatch.setattr(httpx, "AsyncClient", partial(httpx.AsyncClient, transport=httpx.MockTransport(echo)))
    assert await cli(Application, ["manage_jobs", "cursor=2"]) == {"cursor": "2"}
    assert await cli(Application, ["manage_orders", "cursor=2"]) == {"cursor": 2}
    page = await cli(
        Application, ["start", "job=manage_jobs", 'presets=["operations"]', "action=list", "cursor=2"]
    )
    assert page["success"]
