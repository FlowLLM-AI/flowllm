from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path


@dataclass(frozen=True)
class Paths:
    launch: Path
    workspace: Path
    app_name: str
    resource_dir: str = "resource"

    @classmethod
    def resolve(cls, app_name, workspace_dir=None, launch=None, *, resource_dir="resource"):
        start = Path(launch or Path.cwd()).resolve()
        root = start / Path(workspace_dir or "." + app_name).expanduser()
        return cls(start, root.resolve(), app_name, resource_dir)

    @property
    def resource(self):
        return self.workspace / self.resource_dir

    @property
    def daemon(self):
        return self.workspace / "daemon"

    @property
    def identity(self):
        return self.app_name + "-" + sha256(str(self.workspace).encode()).hexdigest()[:16]

    @property
    def logs(self):
        return self.launch / "logs" / self.identity

    @property
    def socket(self):
        # A loopback endpoint with a private discovery file avoids Unix socket path limits.
        return self.daemon / "endpoint.json"
