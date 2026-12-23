import os
from base64 import b64encode
from dataclasses import replace
from hmac import compare_digest

from ..core.access.policy import Caller
from ..schema import FlowError


def service_tokens(cfg, environment):
    """Check the same credential rules before shutdown and on worker startup."""
    tokens = {}
    admin = environment.get(cfg.service.token_env)
    if admin:
        tokens["admin"] = admin
    for name in cfg.access.tokens:
        token = environment.get(name)
        if not token or token in tokens.values() or name in {"admin", "public"}:
            raise ValueError("duplicate or missing credential")
        tokens[name] = token
    local = cfg.service.host in {"127.0.0.1", "localhost", "::1"}
    web = cfg.service.web
    if web.enabled:
        if web.auth.type == "basic":
            password = environment.get(web.auth.password_env)
            if not password or password in tokens.values():
                raise ValueError("missing or reused Web password")
        elif not local:
            raise ValueError("anonymous Web requires loopback")
    if not tokens and not local:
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
        if not self.tokens and cfg.access.anonymous:
            self.users["public"] = Caller("public", cfg.access.roles[cfg.access.anonymous].jobs, "http")
        web = cfg.service.web
        self.web = self.basic = None
        if web.enabled:
            self.web = Caller("web:" + web.role, cfg.access.roles[web.role].jobs, "web").within(app.scope)
            if web.auth.type == "basic":
                raw = web.auth.username + ":" + os.environ[web.auth.password_env]
                self.basic = b"Basic " + b64encode(raw.encode())

        self.users = {key: caller.within(app.scope) for key, caller in self.users.items()}

    def authenticate(self, headers, protocol):
        value = headers.get("authorization", "")
        if protocol == "web":
            if self.web is None or (self.basic and not compare_digest(value.encode(), self.basic)):
                raise FlowError("unauthenticated")
            return self.web
        if not value and "public" in self.users:
            return replace(self.users["public"], protocol=protocol)
        for name, token in self.tokens.items():
            if compare_digest(value.encode(), ("Bearer " + token).encode()):
                return replace(self.users[name], protocol=protocol)
        raise FlowError("unauthenticated")
