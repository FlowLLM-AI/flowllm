from flowllm import Application


def test_shared_workspace(tmp_path, monkeypatch):
    def service(port, **cfg):
        return Application(workspace={"root": str(tmp_path), **cfg}, service={"port": port}).paths

    monkeypatch.setattr("socket.gethostname", lambda: "worker45")
    paths = service(1025)
    assert paths.daemon == tmp_path / "daemon/flowllm-worker45"
    assert paths.logs == tmp_path / "logs/flowllm-worker45"
    assert paths.socket == service(1024).socket
    monkeypatch.setattr("socket.gethostname", lambda: "worker69")
    other = service(1025)
    assert paths.workspace == other.workspace
    assert paths.socket != other.socket
    assert (
        service(1025, instance="alpha", state_root=str(tmp_path / "local")).daemon
        == tmp_path / "local/daemon/alpha"
    )
