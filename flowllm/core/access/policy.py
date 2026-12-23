from contextvars import ContextVar
from dataclasses import dataclass, replace

from ...schema import Actions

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
    if caller.protocol in {"web", "http", "mcp"} and cfg.exposure == "internal":
        return False
    if caller.protocol == "mcp":
        return app.config.service.mcp.enabled and cfg.exposure == "tool" and job.name != "manage_service"
    return True


def project_schema(name, schema, options):
    """Apply the same restrictions to help, MCP and generated instructions."""
    props = schema.setdefault("properties", {})
    if name == "machine_status" and "sections" in options:
        items = props["sections"]["anyOf"][0]["items"]
        items["enum"] = [s for s in items["enum"] if s in options["sections"]]
    if "targets" in options and name in {"manage_task", "manage_jobs", "manage_plugins"}:
        for entry in [schema, *schema.get("oneOf", [])]:
            field = entry.get("properties", {}).get("name")
            if field is not None:
                targets = options["targets"]
                if targets:
                    field["enum"] = list(targets) if "name" in entry.get("required", []) else [*targets, None]
                else:
                    field["type"] = "null"
    if "actions" in options:
        field = props.setdefault("action", {})
        actions = options["actions"]
        field["enum"] = [a for a in field.get("enum", actions) if a in actions]
        schema["required"] = list(dict.fromkeys([*schema.get("required", []), "action"]))
    return schema
