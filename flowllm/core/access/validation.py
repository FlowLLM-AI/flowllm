from .policy import MANAGEMENT, Caller


def validate_access(config, jobs, registry):
    access = config.access
    web = config.service.web
    anonymous = {access.anonymous}
    if web.enabled and web.auth.type == "anonymous":
        anonymous.add(web.role)
    for role in [*access.tokens.values(), access.anonymous, web.role if web.enabled else None]:
        if role is not None and role not in access.roles:
            raise ValueError(f"unknown role: {role}")
    for role, definition in access.roles.items():
        for name, rule in definition.jobs.items():
            if name not in jobs or name == "manage_service":
                raise ValueError(f"access.roles.{role}: unavailable job {name}")
            job = jobs[name]
            if "sections" in rule and name != "machine_status":
                raise ValueError(f"{name}: sections require machine_status")
            if "targets" in rule:
                targets = {
                    "manage_task": set(registry.backends("task")),
                    "manage_jobs": set(jobs),
                    "manage_plugins": set(config.plugins),
                    "manage_components": {
                        f"{kind}.{key}" for kind, group in config.components.items() for key in group
                    },
                }
                allowed = targets.get(name)
                if (allowed is None and not job.supports_targets) or (
                    allowed is not None and set(rule["targets"]) - allowed
                ):
                    raise ValueError(f"access.roles.{role}.{name}: invalid targets")
            if "actions" in rule:
                schema = job.schema(Caller())
                if "action" not in schema.get("properties", {}):
                    raise ValueError(f"{name}: no actions")
                choices = schema["properties"]["action"].get("enum")
                if choices and set(rule["actions"]) - set(choices):
                    raise ValueError(f"{name}: unknown action")
            if web.enabled and role == web.role:
                cfg = job.config
                if not cfg.enabled or cfg.exposure == "internal":
                    raise ValueError(f"service.web: unavailable job {name}")
                if web.read_only and (
                    cfg.effect != "read" or name in MANAGEMENT or job.requires_daemon or cfg.mode != "json"
                ):
                    raise ValueError(f"service.web.read_only rejects {name}")
            if role in anonymous and name in MANAGEMENT:
                raise ValueError("anonymous management is forbidden")
