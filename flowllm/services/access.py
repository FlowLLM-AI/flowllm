import os
from dataclasses import replace
from hmac import compare_digest

from ..core.scope import MANAGEMENT, Caller
from ..schema import FlowError


def service_tokens(cfg, environment):
    """Check the same credential rules before shutdown and on worker startup."""
    tokens = {}
    admin = environment.get(cfg.service.token_env)
    if admin:
        tokens["admin"] = admin
    for name in cfg.access.tokens:
        token = environment.get(name)
        if not token or token in tokens.values() or name == "admin":
            raise ValueError("duplicate or missing credential")
        tokens[name] = token
    if not tokens and cfg.service.host not in {"127.0.0.1", "localhost", "::1"}:
        raise ValueError("external listener requires authentication")
    return tokens


class Access:
    """The same token mapping protects both routes and MCP discovery."""

    def __init__(self, app):
        cfg = app.config
        self.tokens = service_tokens(cfg, os.environ)
        self.users = {}
        if "admin" in self.tokens:
            self.users["admin"] = Caller("admin", None, "http")
        for env, role in cfg.access.tokens.items():
            rules = cfg.access.roles[role].jobs
            if "manage_service" in rules:
                raise ValueError("service control requires an admin token")
            self.users[env] = Caller(env, rules, "http")
        if not self.tokens:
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
