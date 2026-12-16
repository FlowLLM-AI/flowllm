from contextvars import ContextVar
from dataclasses import dataclass, replace

from ..schema import Actions

MANAGEMENT = frozenset(
    ("manage_service", "manage_task", "manage_jobs", "manage_plugins", "manage_components", "machine_status")
)


@dataclass(frozen=True)
class Caller:
    subject: str = "local"
    rules: dict | None = None
    protocol: str = "sdk"

    def allows(self, job, action=None, target=None):
        if self.rules is None:
            return True
        rule = self.rules.get(job)
        if rule is None:
            return False
        if action is not None and "actions" in rule and action not in rule["actions"]:
            return False
        return target is None or "targets" not in rule or target in rule["targets"]

    def within(self, limit):
        """Keep the originating identity and narrow access at an embedded app boundary."""
        if limit.rules is None or self is limit:
            return self
        if self.rules is None:
            return replace(self, rules=limit.rules)
        narrowed = {}
        for name in self.rules.keys() & limit.rules.keys():
            left, right = self.rules[name], limit.rules[name]
            rule = {**left, **right}
            for field in left.keys() & right.keys():
                rule[field] = sorted(set(left[field]).intersection(right[field]))
            narrowed[name] = rule
        return replace(self, rules=narrowed)

    def options(self, job):
        return (self.rules or {}).get(job, {})


current_caller = ContextVar[Caller | None]("caller", default=None)
current_execution = ContextVar[dict | None]("execution", default=None)


def visible(app, caller, job):
    cfg = job.config
    if not cfg.enabled or not caller.allows(job.name):
        return False
    options = caller.options(job.name)
    if job.name == "machine_status" and options.get("sections") == []:
        return False
    actions = options.get("actions")
    if actions is not None and (
        not actions or (isinstance(job.model, Actions) and not job.model.models.keys() & set(actions))
    ):
        return False
    if cfg.backend in {"cron", "background"}:
        return False
    if caller.protocol in {"http", "mcp"}:
        svc = app.config.service
        if not cfg.enable_serve or (svc.jobs is not None and job.name not in svc.jobs):
            return False
        if caller.protocol == "mcp":
            return (
                svc.mcp.enabled
                and cfg.backend == "base"
                and job.name != "manage_service"
                and (svc.mcp.jobs is None or job.name in svc.mcp.jobs)
            )
    return True
