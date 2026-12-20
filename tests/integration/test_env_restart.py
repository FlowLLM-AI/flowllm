"""Exercise local jobs, authenticated CLI calls and two real worker replacements."""

from pathlib import Path


def test_refresh_environment(serve, tmp_path, monkeypatch):
    monkeypatch.delenv("SAMPLE_SETTING", raising=False)
    env = tmp_path / ".env"
    env.write_text("SAMPLE_SETTING=first\n")
    entrypoint = "from sample_app import Sample; from flowllm import run_cli; run_cli(Sample)"
    jobs = {"setting": {"steps": [{"backend": "read_setting"}]}, "manage_service": {"enable_serve": True}}
    with serve(
        Path(__file__).parent,
        entrypoint,
        jobs=jobs,
        start_args=("jobs.setting.enable_serve=true",),
    ) as (http, cli, wait_for):
        assert cli("start", "job=setting")["answer"] == "first"
        assert cli("setting")["answer"] == "first"
        extra = tmp_path / "extra.env"
        extra.write_text("SAMPLE_SETTING=local\n")
        assert cli("start", "--env-file", "extra.env", "job=setting")["answer"] == "local"

        def ready(token, expected):
            response = http.post("/setting", headers={"Authorization": f"Bearer {token}"})
            return response.is_success and response.json()["answer"] == expected

        env.write_text("FLOWLLM_TOKEN=first-secret\nSAMPLE_SETTING=second\n")
        cli("daemon", "restart", "request_key=first")
        wait_for(lambda: ready("first-secret", "second"))
        assert http.post("/setting").status_code == 401
        assert cli("setting")["answer"] == "second"
        headers = {"Authorization": "Bearer first-secret"}
        request = {"action": "restart", "request_key": "second"}
        for bad in ("INVALID LINE=secret-value", "SAMPLE_SETTING=removed-auth"):
            env.write_text(bad)
            reply = http.post("/manage_service", headers=headers, json=request)
            assert not reply.json()["success"]
            assert "secret-value" not in reply.text
            assert ready("first-secret", "second")
        env.write_text("FLOWLLM_TOKEN=second-secret\n")
        assert http.post("/manage_service", headers=headers, json=request).json()["success"]
        wait_for(lambda: ready("second-secret", "missing"))
        assert http.post("/setting", headers=headers).status_code == 401
        assert cli("setting")["answer"] == "missing"
        status = cli("daemon", "status")
        assert status["restart_count"] == 2
        assert "second-secret" not in str(status)
    for path in tmp_path.rglob("*"):
        if path.suffix in {".log", ".db", ".json"}:
            assert b"first-secret" not in path.read_bytes()
            assert b"second-secret" not in path.read_bytes()
