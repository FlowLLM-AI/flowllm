import asyncio
import json
import sys
from functools import partial
from pathlib import Path

import httpx
import pytest
from pydantic import ValidationError

from flowllm import Application, FlowError
from flowllm.daemon import Supervisor
from flowllm.schema import ManageJobsRequest, ManageServiceRequest, ManageTaskRequest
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
    assert await cli(Application, ["manage_jobs", "cursor=2"]) == {"cursor": 2}
    assert await cli(Application, ["manage_orders", "cursor=2"]) == {"cursor": 2}
    page = await cli(
        Application, ["start", "job=manage_jobs", 'presets=["operations"]', "action=list", "cursor=2"]
    )
    assert isinstance(page, dict)
    assert page["success"]


@pytest.mark.parametrize(
    ("model", "action"),
    [(ManageJobsRequest, "list"), (ManageTaskRequest, "list"), (ManageServiceRequest, "history")],
)
def test_management_pagination_normalizes_cursors_in_the_request(model, action):
    assert model.validate({"action": action, "cursor": 2}).cursor == "2"
    assert model.validate({"action": action, "cursor": "002"}).cursor == "002"
    with pytest.raises(ValidationError):
        model.validate({"action": action, "cursor": True})


def test_output_is_a_client_option_for_local_and_remote_jobs(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    out = Path("results/with spaces.txt")
    result = asyncio.run(cli(Application, ["start", "--output", str(out), "job=version"]))
    assert isinstance(result, dict)
    assert result["answer"] == str(out)
    assert out.read_text() == Application.spec.version

    def echo(request):
        assert request.url.path == "/lookup"
        assert json.loads(request.content) == {"output": "business"}
        return httpx.Response(200, json={"success": True, "answer": ["中文", 2]})

    monkeypatch.setattr(httpx, "AsyncClient", partial(httpx.AsyncClient, transport=httpx.MockTransport(echo)))
    asyncio.run(cli(Application, ["lookup", "output=business", f"--output={out}"]))
    assert json.loads(out.read_text()) == ["中文", 2]
    failure = asyncio.run(cli(Application, ["start", "job=unknown", "--output", str(out)]))
    assert isinstance(failure, dict)
    assert failure["success"] is False
    assert json.loads(out.read_text()) == ["中文", 2]
    link = tmp_path / "link"
    link.symlink_to(out.resolve())
    with pytest.raises(FlowError, match="regular output file"):
        asyncio.run(cli(Application, ["start", "job=version", "--output", str(link)]))


def test_stream_output_only_publishes_complete_results(tmp_path, monkeypatch, capsys):
    payload = '{"event":"data","data":"hello"}'
    data = f"data: {payload}\n\n"

    def send(request):
        return httpx.Response(200, text=data, headers={"content-type": "text/event-stream"})

    monkeypatch.setattr(httpx, "AsyncClient", partial(httpx.AsyncClient, transport=httpx.MockTransport(send)))
    path = tmp_path / "stream.txt"
    path.write_text("original")
    args = ["words", "--output", str(path)]
    with pytest.raises(FlowError, match="incomplete_stream"):
        asyncio.run(cli(Application, args))
    assert path.read_text() == "original"
    data += 'data: {"event":"error","data":"failed"}\n\ndata: [DONE]\n\n'
    with pytest.raises(SystemExit):
        asyncio.run(cli(Application, args))
    assert "failed" in capsys.readouterr().err
    assert path.read_text() == "original"
    data = f"data: {payload}\n\ndata: [DONE]\n\n"
    asyncio.run(cli(Application, args))
    assert path.read_text().splitlines() == [payload, "[DONE]"]
