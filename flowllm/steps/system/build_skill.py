"""Render one agent skill from the caller's job and input contracts."""

import json
import re
from dataclasses import replace
from importlib.resources import files
from string import Template

from ...config import Language, resource
from ...core.scope import MANAGEMENT, visible
from ...schema import Request
from .. import BaseStep


class BuildSkill(Request):
    language: Language | None = None


def field_type(field):
    if not isinstance(field, dict):
        return "any"
    if "enum" in field:
        return " | ".join(map(str, field["enum"]))
    if "anyOf" in field:
        options = [
            field_type(f) for f in field["anyOf"] if not isinstance(f, dict) or f.get("type") != "null"
        ]
        return " | ".join(options) or "null"
    if field.get("type") == "array":
        return field_type(field.get("items", {})) + "[]"
    kind = field.get("type", "object")
    return " | ".join(kind) if isinstance(kind, list) else kind


def arguments(schema, labels):
    for branch in schema.get("oneOf", [schema]):
        if not isinstance(branch, dict):
            continue
        required = branch.get("required", [])
        fields = []
        for key, field in branch.get("properties", {}).items():
            if key == "action" and isinstance(field, dict) and "const" in field:
                fields.append(f"{key}={field['const']}")
            else:
                fields.append(f"{key}{'' if key in required else '?'}: {field_type(field)}")
        yield "- " + ("`" + ", ".join(fields) + "`" if fields else labels["none"])
    if schema.get("oneOf") == []:
        yield "- " + labels["unavailable"]


def interfaces(app, caller, job, labels):
    cfg, name = job.config, job.name
    if cfg.backend in {"cron", "background"}:
        return [labels["automatic"]]
    paths = []
    managed = name in {"manage_task", "manage_service"}
    if caller.protocol == "sdk":
        paths.append(labels["managed"] if managed else "Python SDK")
        if name == "build_skill" and caller.rules is None:
            paths.append(f"CLI `{app.spec.app_name} build skill`")
    remote = visible(app, replace(caller, protocol="http"), job)
    if caller.protocol != "mcp" and remote:
        paths.extend([f"CLI `{app.spec.app_name} {name}`", f"HTTP `POST /{name}`"])
    if visible(app, replace(caller, protocol="mcp"), job):
        paths.append(f"MCP `{app.config.service.mcp.tool_name(name)}`")
    if remote and (cfg.requires_auth or name in MANAGEMENT):
        paths.append(labels["auth"])
    return paths


def connection(app, caller, labels):
    # A deployed client may use a proxy. Only local builds describe the configured listener.
    if caller.protocol != "sdk" or caller.rules is not None:
        return ""
    svc = app.config.service
    host: str = svc.host
    host = {"0.0.0.0": "127.0.0.1", "::": "::1"}.get(host, host)
    if ":" in host and not host.startswith("["):
        host = f"[{host}]"
    lines = []
    if app.job_manager.public(replace(caller, protocol="http")):
        lines.append(labels["service"] + "\n")
        if app.job_manager.public(replace(caller, protocol="mcp")):
            lines.append(labels["mcp"])
        lines.append(labels["cli"])
    lines.append(labels["sdk"])
    text = labels["connect"] + "\n\n" + "\n".join(lines)
    return Template(text).substitute(
        app=app.spec.app_name, url=f"http://{host}:{svc.port}", path=svc.mcp.path
    )


def introduction(app, caller, language, locale):
    if caller.protocol != "sdk" or caller.rules is not None:
        return ""

    def select(templates, default=None):
        return templates.get(app.spec.version, templates.get("$version", default))

    templates = select(app.config.skill.templates, {})
    localized = select(locale.get("templates", {}))
    template = Template(templates.get(language) or localized or templates.get("en", ""))
    # An example is useful only while all the commands it mentions are published.
    commands = app.job_manager.public(replace(caller, protocol="http"))
    values = {"app": app.spec.app_name, "version": app.spec.version}
    for key in template.get_identifiers():
        if key.startswith("cli_"):
            job = key.removeprefix("cli_")
            if job not in commands:
                return ""
            values[key] = f"{app.spec.app_name} {job}"
    return template.safe_substitute(values).strip()


class BuildSkillStep(BaseStep):
    input_model = BuildSkill

    async def execute(self):
        ctx = self.context
        app, caller = ctx.app, ctx.caller
        config = app.config.skill
        language = ctx.request.language or config.language
        labels = resource(f"flowllm.builtin:skill/{language}.yaml")
        ref = app.spec.skill_locales.get(language)
        locale = resource(ref) if ref else {}
        descriptions = labels.get("jobs", {}) | locale.get("jobs", {})
        name, version = app.spec.app_name, app.spec.version
        slug = re.sub("[^a-z0-9]+", "-", name.lower())[:64].rstrip("-")
        if caller.protocol == "sdk":
            jobs = {n: j for n, j in app.job_manager.jobs.items() if j.config.enabled and caller.allows(n)}
        else:
            jobs = app.job_manager.public(caller)

        summary = Template(labels["description"]).substitute(app=name, names=", ".join(jobs)[:800])
        parts = []
        for key, job in jobs.items():
            cfg = job.config
            override = cfg.description_zh if language == "zh" else ""
            description = override or descriptions.get(key) or cfg.description
            parts.append(f"## `{key}` · {cfg.backend}")
            if description:
                parts.append(description)
            parts.append(" · ".join(interfaces(app, caller, job, labels)))
            if cfg.backend not in {"cron", "background"}:
                parts.append("\n".join(arguments(job.schema(caller), labels)))
        layout = files("flowllm.builtin").joinpath("skill", "SKILL.md.tmpl")
        markdown = Template(layout.read_text(encoding="utf-8")).substitute(
            name=json.dumps(slug),
            description=json.dumps(summary[:1024], ensure_ascii=False),
            app=name,
            introduction=introduction(app, caller, language, locale),
            connection=connection(app, caller, labels),
            guide=labels["guide"].strip(),
            jobs="\n\n".join(parts),
        )
        ctx.response.answer = re.sub(r"\n{3,}", "\n\n", markdown)
        ctx.response.metadata.update(skill_name=slug, language=language, version=version, jobs=len(jobs))
