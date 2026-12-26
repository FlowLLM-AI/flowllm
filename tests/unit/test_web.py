"""The browser has a separate identity, even on the same port."""

from unittest.mock import AsyncMock

import pytest
from fastapi import Request
from fastapi.testclient import TestClient

from flowllm import Application
from flowllm.schema import Response
from flowllm.services import HttpService
from flowllm.services.restart import RestartHandoff, record_restart


@pytest.fixture
def web(tmp_path, monkeypatch):
    monkeypatch.setenv("FLOWLLM_TOKEN", "admin-only")
    monkeypatch.setenv("FLOWLLM_WEB_PASSWORD", "viewer-only")
    root = tmp_path / "dist"
    (root / "assets").mkdir(parents=True)
    (root / "index.html").write_text("<h1>Studio</h1>")
    (root / "assets/main-deadbeef.js").write_text("1")
    (root / "link").symlink_to(tmp_path / "outside")
    (tmp_path / "outside").write_text("private")
    return {
        "service": {"web": {"enabled": True, "static_dir": str(root)}, "mcp": {"enabled": False}},
        "access": {"roles": {"studio": {"jobs": {"version": {}, "help": {}}}}},
    }


def test_web_credentials_and_navigation(web):
    auth = ("studio", "viewer-only")
    admin = {"Authorization": "Bearer admin-only"}
    app = Application(**web)
    assert "admin-only" not in app.runtime_plan.payload
    assert "viewer-only" not in app.runtime_plan.payload
    with TestClient(HttpService(app).api) as client:
        for path in ("/", "/index.html", "/assets/main-deadbeef.js", "/route"):
            assert client.get(path).status_code == 401
        assert client.get("/", auth=auth).headers["cache-control"] == "no-store"
        assert "immutable" in client.get("/assets/main-deadbeef.js", auth=auth).headers["cache-control"]
        nav = {"Accept": "text/html"}
        assert client.get("/route", auth=auth, headers=nav).text == "<h1>Studio</h1>"
        assert client.get("/route", auth=auth).status_code == 404
        for path in (
            "/assets/missing",
            "/missing.js",
            "/api/test",
            "/jobs/test",
            "/mcp",
            "/daemon",
            "/link",
            "/%2e%2e/outside",
        ):
            assert client.get(path, auth=auth, headers=nav).status_code == 404
        assert client.post("/api/version", headers=admin).status_code == 401
        assert client.post("/jobs/version", auth=auth).status_code == 401
        assert client.post("/api/health_check", auth=auth).status_code == 404
        assert client.post("/jobs/health_check", headers=admin).status_code == 200
        result = client.post("/api/help", auth=auth).json()
        assert {r["name"] for r in result["answer"]} == {"help", "version"}
        assert set(result["metadata"]) == {"duration_ms", "request_id"}
        for response in (
            client.post("/jobs/version", headers=admin, json={"bad": True}),
            client.post("/api/version", auth=auth, json={"bad": True}),
        ):
            assert response.status_code == 422
            assert response.json()["metadata"]["error"]["code"] == "invalid_request"


@pytest.mark.parametrize("effect", [None, "submit", "manage", "write"])
def test_read_only_requires_an_explicit_read(web, effect):
    with pytest.raises(ValueError, match="read_only"):
        Application(**web, jobs={"version": {"effect": effect}})


def test_web_preflight_and_local_anonymous(web, monkeypatch):
    monkeypatch.delenv("FLOWLLM_WEB_PASSWORD")
    with pytest.raises(ValueError, match="password"):
        HttpService(Application(**web))
    service = web["service"]
    service["web"]["auth"] = {"type": "anonymous"}
    with TestClient(HttpService(Application(**web)).api) as client:
        assert (
            client.post("/api/health_check", headers={"Authorization": "Bearer admin-only"}).status_code
            == 404
        )
    service["host"] = "0.0.0.0"
    with pytest.raises(ValueError, match="loopback"):
        HttpService(Application(**web))
    del service["web"]["static_dir"]
    with pytest.raises(ValueError, match="web_assets"):
        Application(**web)
    with pytest.raises(ValueError, match="MCP path"):
        Application(service={"mcp": {"path": "/api/version"}})


def test_anonymous_web_cannot_manage_jobs(web):
    web["service"]["web"].update(auth={"type": "anonymous"}, read_only=False)
    web["access"]["roles"]["studio"]["jobs"]["manage_jobs"] = {}
    web.update(presets=["operations"], jobs={"manage_jobs": {"expose": True}})
    with pytest.raises(ValueError, match="anonymous management"):
        Application.plan(web)
    web["service"]["web"]["auth"] = {"type": "basic"}
    Application.plan(web)


@pytest.mark.parametrize(
    ("status", "body"), [(200, b"next"), (202, b"next"), (200, b"error"), (500, b"next")]
)
@pytest.mark.parametrize("disconnected", [False, True])
async def test_restart_requires_a_complete_successful_reply(status, body, disconnected):
    daemon = AsyncMock()
    scope = {"type": "http", "method": "POST"}
    receive = AsyncMock(return_value={"type": "http.disconnect" if disconnected else "http.request"})

    async def respond(scope, receive, send):
        receipt = Response(
            metadata={"job": "manage_service", "action": "restart"},
            answer={"state": "reserved", "restart_id": "next"},
        )
        assert record_restart(Request(scope), receipt)
        await send({"type": "http.response.start", "status": status})
        await send({"type": "http.response.body", "body": body, "more_body": True})
        daemon.internal.assert_not_awaited()
        await send({"type": "http.response.body", "body": b"last"})

    async def write(message):
        daemon.internal.assert_not_awaited()

    await RestartHandoff(respond, daemon)(scope, receive, write)
    if disconnected or status == 500 or body == b"error":
        daemon.internal.assert_not_awaited()
    else:
        daemon.internal.assert_awaited_once_with("confirm", restart_id="next")
