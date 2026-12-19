import re
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal, get_args
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import BaseModel, ConfigDict, Field, JsonValue, field_validator, model_validator

from .machine import Section

Language = Literal["en", "zh"]


@dataclass(frozen=True)
class AppSpec:
    app_name: str
    version: str
    defaults: str | None = None
    presets: dict = field(default_factory=dict, kw_only=True)
    skill_locales: dict[Language, str] = field(default_factory=dict, kw_only=True)

    def __post_init__(self):
        if not re.fullmatch(r"[a-zA-Z][\w-]*", self.app_name):
            raise ValueError("invalid app_name")


class Settings(BaseModel):
    model_config = ConfigDict(extra="forbid")


class MCPConfig(Settings):
    enabled: bool = True
    path: str = "/mcp"
    prefix: str = Field(default="", pattern=r"^[a-zA-Z0-9_.-]*$", max_length=127)
    jobs: list[str] | None = None

    def tool_name(self, job_name: str) -> str:
        name = self.prefix + job_name
        if len(name) > 128:
            raise ValueError(f"MCP tool name exceeds 128 characters for job {job_name}")
        return name

    @field_validator("path")
    @classmethod
    def canonical(cls, v):
        if not re.fullmatch(r"(/[a-zA-Z0-9_-]+)+", v) or v in ("/docs", "/redoc"):
            raise ValueError("invalid MCP path")
        return v


class ServiceConfig(Settings):
    host: str = "127.0.0.1"
    port: int = Field(default=8080, ge=1, le=65535)
    jobs: list[str] | None = None
    mcp: MCPConfig = Field(default_factory=MCPConfig)
    token_env: str = "FLOWLLM_TOKEN"

    @property
    def client_url(self) -> str:
        host = {"0.0.0.0": "127.0.0.1", "::": "::1"}.get(self.host, self.host)
        if ":" in host and not host.startswith("["):
            host = f"[{host}]"
        return f"http://{host}:{self.port}"


class SkillConfig(Settings):
    language: Language = "en"
    description: str = ""
    examples: dict[str, dict[str, JsonValue]] = Field(default_factory=dict)
    templates: dict[str, dict[Language, str]] = Field(default_factory=dict)


def next_cron(expression: str, current: datetime) -> datetime | None:
    """Distinguish an exhausted calendar from one with no possible date."""
    from croniter import CroniterBadDateError, croniter

    try:
        return croniter(expression, current, max_years_between_matches=130).get_next(datetime).astimezone(UTC)
    except CroniterBadDateError:
        # Only a calendar with a previous occurrence can be complete.
        croniter(expression, current, max_years_between_matches=130).get_prev(datetime)
        return None


class JobConfig(Settings):
    backend: str = "base"
    description: str = ""
    description_zh: str = ""
    enabled: bool = True
    enable_serve: bool = False
    requires_auth: bool = False
    parameters: dict | None = None
    steps: list[dict] = Field(default_factory=list)
    init_steps: list[dict] = Field(default_factory=list)
    cron_steps: list[dict] = Field(default_factory=list)
    cron: str | None = None
    lock_group: str | None = None
    cancellable: bool = False
    interval: float = Field(default=1, gt=0)

    @model_validator(mode="after")
    def stages(self):
        if self.backend == "cron":
            if self.steps or not self.cron_steps or not self.cron:
                raise ValueError("Cron needs cron and cron_steps")
        elif not self.steps or self.cron or self.init_steps or self.cron_steps:
            raise ValueError("non-Cron Job needs steps only")
        return self


class DaemonSettings(Settings):
    max_running: int = Field(default=8, ge=1)
    max_queued: int = Field(default=100, ge=0)
    history_limit: int = Field(default=1000, ge=1)
    retention_days: int = Field(default=7, ge=1)
    failure_days: int = Field(default=30, ge=1)
    dedup_days: int = Field(default=30, ge=1)
    cleanup_interval: float = Field(default=21600, gt=0)
    drain_timeout: float = Field(default=15, gt=0)
    startup_timeout: float = Field(default=45, gt=0)


class LogSettings(Settings):
    level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    max_file_mb: int = Field(default=50, ge=1)
    backup_count: int = Field(default=5, ge=1)
    total_limit_mb: int = Field(default=1024, ge=1)
    task_retention_days: int = Field(default=7, ge=1)


JobRule = dict[Literal["actions", "targets", "sections"], list[str]]


class Role(Settings):
    jobs: dict[str, JobRule]

    @field_validator("jobs")
    @classmethod
    def valid_sections(cls, jobs):
        sections = jobs.get("machine_status", {}).get("sections", [])
        if set(sections) - set(get_args(Section)):
            raise ValueError("unknown machine_status.sections entry")
        return jobs


class Access(Settings):
    roles: dict[str, Role] = Field(default_factory=dict)
    tokens: dict[str, str] = Field(default_factory=dict)


def valid_component_type(kind: str) -> bool:
    return kind not in {"step", "job", "task"} and bool(re.fullmatch(r"[\w-]+", kind))


class ApplicationConfig(Settings):
    workspace_dir: str | None = None
    resource_dir: str = "resource"
    presets: list[str] = Field(default_factory=list)
    plugins: list[str] = Field(default_factory=list)
    timezone: str = "UTC"
    job_history_limit: int = Field(default=100, ge=0)
    skill: SkillConfig = Field(default_factory=SkillConfig)
    service: ServiceConfig = Field(default_factory=ServiceConfig)
    daemon: DaemonSettings = Field(default_factory=DaemonSettings)
    logging: LogSettings = Field(default_factory=LogSettings)
    access: Access = Field(default_factory=Access)
    components: dict[str, dict[str, dict[str, Any]]] = Field(default_factory=dict)
    jobs: dict[str, JobConfig] = Field(default_factory=dict)

    @field_validator("resource_dir")
    @classmethod
    def relative_resource_dir(cls, value):
        path = Path(value)
        if not value.strip() or not path.parts or path.is_absolute() or ".." in path.parts or "\x00" in value:
            raise ValueError("resource_dir must be a relative directory inside the workspace")
        return str(path)

    @field_validator("timezone")
    @classmethod
    def valid_zone(cls, value):
        try:
            ZoneInfo(value)
        except ZoneInfoNotFoundError as exc:
            raise ValueError("unknown timezone") from exc
        return value

    @model_validator(mode="after")
    def names(self):
        for name, job in self.jobs.items():
            if job.enabled and job.cron:
                try:
                    next_cron(job.cron, datetime.now(ZoneInfo(self.timezone)))
                except (ValueError, KeyError, OverflowError) as exc:
                    raise ValueError(f"jobs.{name}.cron: invalid schedule or impossible date") from exc
            if not re.fullmatch("[a-zA-Z][a-zA-Z0-9_]*", name) or name in {
                "start",
                "daemon",
                "plugins",
                "docs",
                "redoc",
            }:
                raise ValueError(f"invalid or reserved job {name}")
            if self.service.mcp.enabled and self.service.mcp.path == "/" + name:
                raise ValueError(f"MCP conflicts with {name}")
        for allowed in (self.service.jobs, self.service.mcp.jobs):
            if allowed and set(allowed) - self.jobs.keys():
                raise ValueError("unknown service job")
        for key, names in self.components.items():
            if not valid_component_type(key) or not all(re.fullmatch(r"[\w-]+", x) for x in names):
                raise ValueError(f"invalid component: {key}")
        return self
