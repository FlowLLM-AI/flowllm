"""Generate one CLI guide with a compact MCP mapping for the same visible jobs."""

import json
import re
import shlex
from dataclasses import replace
from importlib.resources import files
from string import Template

from ...config import Language, parse, resource
from ...core.registry import register
from ...core.scope import MANAGEMENT
from ...schema import FlowError, Request
from .. import BaseStep

SYSTEM = MANAGEMENT | {"version", "help", "health_check", "build_skill"}


class BuildSkill(Request):
    language: Language | None = None


def field_type(field):
    if not isinstance(field, dict):
        return "any"
    if "enum" in field:
        return " / ".join(map(str, field["enum"]))
    if "anyOf" in field:
        return " / ".join(t for t in map(field_type, field["anyOf"]) if t != "null") or "null"
    if field.get("type") == "array":
        return field_type(field.get("items", {})) + "[]"
    kind = field.get("type", "object")
    return " / ".join(kind) if isinstance(kind, list) else kind


def sensitive(key, field, value=None, *, root=None, seen=frozenset()):
    """Check the supplied values before rendering either CLI or MCP examples."""
    if re.search("password|token|secret|api[_-]?key|credential", key, re.I):
        return True
    field = field if isinstance(field, dict) else {}
    if field.get("writeOnly"):
        return True
    if id(field) in seen:
        return False
    if root is None:
        root = field
    # Pydantic uses local definitions for nested request models.
    ref = field.get("$ref", "")
    branches = [branch for kind in ("anyOf", "oneOf", "allOf") for branch in field.get(kind, [])]
    if ref.startswith("#/$defs/"):
        branches.append(root.get("$defs", {}).get(ref.removeprefix("#/$defs/")))
    if any(sensitive(key, branch, value, root=root, seen=seen | {id(field)}) for branch in branches):
        return True
    if isinstance(value, dict):
        fields = field.get("properties", {})
        return any(
            sensitive(k, fields.get(k, field.get("additionalProperties")), v, root=root)
            for k, v in value.items()
        )
    if isinstance(value, list):
        return any(sensitive("", field.get("items"), item, root=root) for item in value)
    return False


def default_value(key, field, local):
    if not local or not isinstance(field, dict) or sensitive(key, field):
        return ""
    value = field.get("default")
    if value is None or isinstance(value, (dict, list)):
        return ""
    return json.dumps(value, ensure_ascii=False).replace("|", r"\|").replace("`", r"\u0060")


def fields(branch, local):
    for key, field in branch.get("properties", {}).items():
        kind = field_type(field).replace("|", r"\|")
        yield key, kind, key in branch.get("required", []), default_value(key, field, local)


def parameters(schema, labels, local):
    """Keep each action and its required arguments on a single row."""
    branches = [b for b in schema.get("oneOf", [schema]) if isinstance(b, dict) and b.get("properties")]
    actions = [b["properties"].get("action") for b in branches]
    if branches and all(isinstance(a, dict) and "const" in a for a in actions):
        rows = [labels["actions"], "|---|---|---|"]
        for branch, action in zip(branches, actions, strict=True):
            required, optional = [], []
            for key, kind, needed, default in fields(branch, local):
                if key == "action":
                    continue
                value = f"={default}" if default else ""
                (required if needed else optional).append(f"`{key}{value}` ({kind})")
            rows.append(
                f"| `action={action['const']}` | {', '.join(required) or '—'} | {', '.join(optional) or '—'} |"
            )
        yield "\n".join(rows)
        return
    for branch in branches:
        rows = [labels["parameters"], "|---|---|---|---|"]
        for key, kind, needed, default in fields(branch, local):
            flag = labels["required" if needed else "optional"]
            cell = f"`{default}`" if default else "—"
            rows.append(f"| `{key}` | {kind} | {flag} | {cell} |")
        yield "\n".join(rows)


def argument(key, value):
    # The CLI decodes JSON first. Strings such as "123" must keep their quotes.
    raw = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    if isinstance(value, str) and parse([f"{key}={value}"]) == {key: value}:
        raw = value
    return f"{key}={raw}"


def command(app, job, caller, args, schema):
    name = f"{app.spec.app_name} {job.name}"
    if args is None:
        return name
    if sensitive("", schema, args):
        raise FlowError("invalid_example", job.name)
    # Validate examples without invoking the job or its providers.
    job.prepare_call(args, caller)
    tokens = [argument(k, v) for k, v in args.items()]
    if "config" in args or parse(tokens) != args:
        raise FlowError("invalid_example", job.name)
    return shlex.join([app.spec.app_name, job.name, *tokens])


def introduction(app, language, locale, commands):
    def select(templates, default=None):
        return templates.get(app.spec.version, templates.get("$version", default))

    templates = select(app.config.skill.templates, {})
    localized = select(locale.get("templates", {}))
    template = Template(templates.get(language) or localized or templates.get("en", ""))
    values = {"app": app.spec.app_name, "version": app.spec.version}
    values.update({f"cli_{name}": cmd for name, cmd in commands.items()})
    if any(k.startswith("cli_") and k not in values for k in template.get_identifiers()):
        return ""
    return template.safe_substitute(values).strip()


def mcp_section(service, tools, commands, examples, labels, url):
    if not tools:
        return ""
    lines = ["## " + labels["mcp"]]
    if url:
        lines.append(Template(labels["endpoint"]).substitute(url=url, path=service.mcp.path))
    lines.append(labels["mapping"])
    names = ", ".join(f"`{n}` → `{t}`" if n != t else f"`{t}`" for n, t in tools.items())
    lines.append(Template(labels["published"]).substitute(names=names))
    for name, args in examples.items():
        if name in tools:
            lines.append(
                Template(labels["equivalent"]).substitute(
                    command=commands[name], tool=tools[name], args=json.dumps(args, ensure_ascii=False)
                )
            )
            break
    return "\n\n".join(lines)


def catalog(app, caller, examples):
    """Resolve each visible schema once, within this caller's scope."""
    mcp = app.job_manager.public(replace(caller, protocol="mcp"))
    visible = mcp if caller.protocol == "mcp" else app.job_manager.public(replace(caller, protocol="http"))
    jobs = {n: visible[n] for n in sorted(visible, key=SYSTEM.__contains__)}
    schemas = {n: job.schema(caller) for n, job in jobs.items()}
    commands = {n: command(app, job, caller, examples.get(n), schemas[n]) for n, job in jobs.items()}
    tools = {n: app.config.service.mcp.tool_name(n) for n in jobs if n in mcp}
    return jobs, schemas, commands, tools


@register("build_skill_step")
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
        local = caller.protocol == "sdk" and caller.rules is None
        service = app.config.service
        examples = config.examples if local else {}
        jobs, schemas, commands, tools = catalog(app, caller, examples)
        url = service.client_url if local and jobs else ""
        summary = Template(labels["description"]).substitute(app=name)
        quick = []
        if url:
            quick.append(Template(labels["service"]).substitute(app=name, url=url))
        if jobs:
            quick.append(Template(labels["cli"]).substitute(app=name))
        if local:
            summary = locale.get("description") or config.description or summary
            quick.append(introduction(app, language, locale, commands))
            # This command writes a local file even when the job has no service route.
            jobs["build_skill"] = app.job_manager.jobs["build_skill"]
            if "build_skill" not in schemas:
                schemas["build_skill"] = jobs["build_skill"].schema(caller)
            commands["build_skill"] = f"{name} build skill language={language}"
        if "help" in jobs:
            quick.append(Template(labels["help"]).substitute(app=name))
        quick.append(labels["result"])

        parts = []
        for key, job in jobs.items():
            cfg = job.config
            override = cfg.description_zh if language == "zh" else ""
            description = override or descriptions.get(key) or cfg.description
            parts.append(f"### `{commands[key]}`")
            if description:
                parts.append(description)
            if cfg.requires_auth or key in MANAGEMENT:
                parts.append(labels["auth"])
            if job.requires_daemon:
                parts.append(labels["managed"])
            if cfg.backend == "stream":
                parts.append(labels["stream"])
            parts.extend(parameters(schemas[key], labels, local))

        layout = files("flowllm.builtin").joinpath("skill", "SKILL.md.tmpl")
        ctx.response.answer = (
            Template(layout.read_text(encoding="utf-8"))
            .substitute(
                name=json.dumps(slug),
                description=json.dumps(summary[:1024], ensure_ascii=False),
                app=name,
                quick_start="## " + labels["quick"] + "\n\n" + "\n\n".join(filter(None, quick)),
                tools=labels["tools"],
                commands="\n\n".join(parts),
                mcp=mcp_section(service, tools, commands, examples, labels, url),
            )
            .rstrip()
            + "\n"
        )
        ctx.response.metadata.update(skill_name=slug, language=language, version=version, jobs=len(jobs))
