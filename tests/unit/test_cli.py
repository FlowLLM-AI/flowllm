import json
import sys
from functools import partial

import httpx
import pytest
from pydantic import ValidationError

from flowllm import Application, FlowError
from flowllm.daemon import Supervisor
from flowllm.schema import ManageJobsRequest
from flowllm.services.cli import cli, run_cli


def mock_http(monkeypatch, handler):
    client = partial(httpx.AsyncClient, transport=httpx.MockTransport(handler))
    monkeypatch.setattr(httpx, "AsyncClient", client)


@pytest.mark.parametrize("job", ["", "job=x", " "])
async def test_invalid_local_job_never_starts_daemon(job, monkeypatch):
    async def unexpected_start(self):
        pytest.fail("A job argument must never start the daemon")

    monkeypatch.setattr(Supervisor, "run", unexpected_start)
    with pytest.raises(FlowError, match="job"):
        await cli(Application, ["run", job])


@pytest.mark.parametrize("body", [{"detail": "not found"}, {"success": False, "metadata": {"error": {}}}])
def test_remote_http_errors_exit_unsuccessfully(body, monkeypatch, capsys):
    mock_http(monkeypatch, lambda request: httpx.Response(404, json=body))
    monkeypatch.setattr(sys, "argv", ["flowllm", "query"])
    with pytest.raises(SystemExit) as error:
        run_cli(Application)
    assert error.value.code == 1
    captured = capsys.readouterr()
    if "success" in body:
        assert json.loads(captured.out) == body
    else:
        assert "404" in captured.err


def test_validation_location_without_input(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["flowllm", "config", "check", "service.port=sample-value"])
    with pytest.raises(SystemExit):
        run_cli(Application)
    error = capsys.readouterr().err
    assert "service.port" in error
    assert "sample-value" not in error


def test_duplicate_config_key_includes_filename_and_line(tmp_path):
    from flowllm.config import read_config

    path = tmp_path / "duplicate.yaml"
    path.write_text("service:\n  port: 8080\n  port: 8090\n")
    with pytest.raises(FlowError, match=r"duplicate\.yaml.*line 3"):
        read_config(path)
    path.write_text("service: &base\n  port: 8080\nexample:\n  <<: *base\n  port: 8090\n")
    assert read_config(path)["example"]["port"] == 8090


async def test_management_cursor_round_trip(tmp_path):
    cfg = tmp_path / "app.yaml"
    cfg.write_text("presets: [operations]\njobs: {manage_jobs: {expose: true}}")
    args = ["run", "manage_jobs", "--config", str(cfg), "action=list", "limit=2"]
    first = await cli(Application, args)
    assert isinstance(first, dict)
    cursor = first["answer"]["next_cursor"]
    second = await cli(Application, [*args, f"cursor={cursor}"])
    assert isinstance(second, dict)
    assert len(second["answer"]["items"]) == 2
    assert first["answer"]["items"] != second["answer"]["items"]
    with pytest.raises(ValidationError):
        ManageJobsRequest.validate({"action": "list", "cursor": True})


async def test_output_is_a_client_option_for_local_and_remote_jobs(tmp_path, monkeypatch):
    out = tmp_path / "results/with spaces.txt"
    result = await cli(Application, ["run", "version", "--output", str(out)])
    assert isinstance(result, dict)
    assert result["answer"] == str(out)
    assert out.read_text() == Application.spec.version

    def echo(request):
        assert request.url.path == "/jobs/lookup"
        assert json.loads(request.content) == {"output": "business", "cursor": 2}
        return httpx.Response(200, json={"success": True, "answer": ["中文", 2]})

    mock_http(monkeypatch, echo)
    await cli(Application, ["lookup", "output=business", "cursor=2", f"--output={out}"])
    assert json.loads(out.read_text()) == ["中文", 2]
    failure = await cli(Application, ["run", "unknown", "--output", str(out)])
    assert isinstance(failure, dict)
    assert failure["success"] is False
    assert json.loads(out.read_text()) == ["中文", 2]
    link = tmp_path / "link"
    link.symlink_to(out.resolve())
    with pytest.raises(FlowError, match="regular output file"):
        await cli(Application, ["run", "version", "--output", str(link)])


async def test_stream_output_only_publishes_complete_results(tmp_path, monkeypatch, capsys):
    payload = '{"event":"data","data":"hello"}'
    data = f"data: {payload}\n\n"

    def send(request):
        return httpx.Response(200, text=data, headers={"content-type": "text/event-stream"})

    mock_http(monkeypatch, send)
    path = tmp_path / "stream.txt"
    path.write_text("original")
    args = ["words", "--output", str(path)]
    with pytest.raises(FlowError, match="incomplete_stream"):
        await cli(Application, args)
    assert path.read_text() == "original"
    data += 'data: {"event":"error","data":"failed"}\n\ndata: [DONE]\n\n'
    with pytest.raises(SystemExit):
        await cli(Application, args)
    assert "failed" in capsys.readouterr().err
    assert path.read_text() == "original"
    data = f"data: {payload}\n\ndata: [DONE]\n\n"
    await cli(Application, args)
    assert path.read_text().splitlines() == [payload, "[DONE]"]


async def test_remote_profile_is_chosen_by_the_service(monkeypatch):
    from typing import ClassVar

    from flowllm import Profile

    class Cluster(Application):
        profiles: ClassVar = {"online": Profile(), "offline": Profile()}

    def check(request):
        assert str(request.url) == "http://localhost:1025/jobs/list_runs"
        assert json.loads(request.content) == {"profile": "business", "config": "sample", "job": "score"}
        return httpx.Response(200, json={"success": True, "answer": []})

    monkeypatch.setenv("FLOWLLM_URL", "http://localhost:1025")
    mock_http(monkeypatch, check)
    result = await cli(Cluster, ["list_runs", "profile=business", "config=sample", "job=score"])
    assert result == {"success": True, "answer": []}
    with pytest.raises(FlowError, match="profile is required"):
        await cli(Cluster, ["config", "check"])


@pytest.mark.parametrize("flags", ["expose: false", "enabled: false, expose: true"])
async def test_local_cli_respects_job_flags(tmp_path, flags):
    config = tmp_path / "app.yaml"
    config.write_text(f"jobs:\n  version: {{{flags}}}\n")
    args = ["--config", str(config)]
    result = await cli(Application, ["run", "version", *args])
    assert isinstance(result, dict)
    assert result["metadata"]["error"]["code"] == "not_found"
    listing = await cli(Application, ["run", "help", *args])
    assert isinstance(listing, dict)
    assert "version" not in {job["name"] for job in listing["answer"]}
