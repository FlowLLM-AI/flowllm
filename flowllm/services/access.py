import os
from dataclasses import replace
from hmac import compare_digest

from ..core.scope import MANAGEMENT, Caller
from ..schema import FlowError


class Access:
    """The same token mapping protects both routes and MCP discovery."""

    def __init__(self, app):
        cfg = app.config
        self.tokens = {}
        self.users = {}
        admin = os.getenv(cfg.service.token_env)
        if admin:
            self.users["admin"] = Caller("admin", None, "http")
            self.tokens["admin"] = admin
        for env, role in cfg.access.tokens.items():
            token = os.environ[env]
            if not token or token in self.tokens.values() or env == "admin":
                raise ValueError("duplicate or missing credential")
            rules = cfg.access.roles[role].jobs
            if "manage_service" in rules:
                raise ValueError("service control requires an admin token")
            self.users[env] = Caller(env, rules, "http")
            self.tokens[env] = token
        if not self.tokens:
            if cfg.service.host not in {"127.0.0.1", "localhost", "::1"}:
                raise ValueError("external listener requires authentication")
            self.users["public"] = Caller(
                "public",
                {
                    name: {}
                    for name, job in cfg.jobs.items()
                    if name not in MANAGEMENT and not job.requires_auth
                },
                "http",
            )

        self.users = {key: caller.within(app.scope) for key, caller in self.users.items()}

    def authenticate(self, headers, protocol):
        if not self.tokens:
            return replace(self.users["public"], protocol=protocol)
        value = headers.get("authorization", "")
        for name, token in self.tokens.items():
            if compare_digest(value.encode(), ("Bearer " + token).encode()):
                return replace(self.users[name], protocol=protocol)
        raise FlowError("unauthenticated")
