import re
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from types import ModuleType
from typing import Any, Literal, get_args
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import BaseModel, ConfigDict, Field, JsonValue, field_validator, model_validator

from .machine import Section

Language = Literal["en", "zh"]


class Settings(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, hide_input_in_errors=True)


@dataclass(frozen=True)
class Profile:
    modules: tuple[ModuleType, ...] = ()
    defaults: str | None = None
    settings_model: type[Settings] | None = None


@dataclass(frozen=True)
class AppSpec:
    app_name: str
    version: str
    defaults: str | None = None
    web_assets: str | None = field(default=None, kw_only=True)
    settings_model: type[Settings] = field(default=Settings, kw_only=True)
    presets: dict = field(default_factory=dict, kw_only=True)
    skill_locales: dict[Language, str] = field(default_factory=dict, kw_only=True)

    def __post_init__(self):
        if not re.fullmatch(r"[a-zA-Z][\w-]*", self.app_name):
            raise ValueError("invalid app_name")


class MCPConfig(Settings):
    enabled: bool = True
    path: str = "/mcp"
    prefix: str = Field(default="", pattern=r"^[a-zA-Z0-9_.-]*$", max_length=127)

    def tool_name(self, job_name: str) -> str:
        name = self.prefix + job_name
        if len(name) > 128:
            raise ValueError(f"MCP tool name exceeds 128 characters for job {job_name}")
        return name

    @field_validator("path")
    @classmethod
    def canonical(cls, v):
        if not re.fullmatch(r"(/[a-zA-Z0-9_-]+)+", v) or v.split("/")[1] in {
            "api",
            "daemon",
            "jobs",
            "assets",
            "docs",
            "redoc",
            "openapi.json",
        }:
            raise ValueError("invalid MCP path")
        return v


class WebAuth(Settings):
    type: Literal["basic", "anonymous"] = "basic"
    username: str = Field(default="studio", min_length=1, pattern="^[^:]+$")
    password_env: str = Field(default="FLOWLLM_WEB_PASSWORD", pattern=r"^[a-zA-Z_][a-zA-Z0-9_]*$")


class WebConfig(Settings):
    enabled: bool = False
    role: str = "studio"
    read_only: bool = True
    max_body_bytes: int = Field(default=1048576, ge=1)
    auth: WebAuth = Field(default_factory=WebAuth)
    static_dir: str | None = None


class ServiceConfig(Settings):
    web: WebConfig = Field(default_factory=WebConfig)
    host: str = "127.0.0.1"
    port: int = Field(default=8080, ge=1, le=65535)
    mcp: MCPConfig = Field(default_factory=MCPConfig)
    token_env: str = Field(default="FLOWLLM_TOKEN", pattern=r"^[a-zA-Z_][a-zA-Z0-9_]*$")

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


class Binding(Settings):
    backend: str = Field(min_length=1)
    settings: dict[str, Any] = Field(default_factory=dict)
    refs: dict[str, str] = Field(default_factory=dict)


class JobConfig(Settings):
    mode: Literal["json", "stream"] = "json"
    exposure: Literal["internal", "http", "tool"] = "internal"
    effect: Literal["read", "write", "submit", "manage"] | None = None
    tasks: list[str] = Field(default_factory=list)
    description: str = ""
    description_zh: str = ""
    enabled: bool = True
    parameters: dict | None = None
    steps: list[Binding] = Field(min_length=1)
    cancellable: bool = False

    @model_validator(mode="after")
    def permissions(self):
        if self.mode == "stream" and self.exposure == "tool":
            raise ValueError("stream jobs require http or internal exposure")
        if self.tasks and self.effect != "submit":
            raise ValueError("task submission requires effect=submit")
        return self


class Schedule(Settings):
    job: str
    params: dict[str, JsonValue] = Field(default_factory=dict)
    role: str | None = None
    cron: str | None = None
    interval: float | None = Field(default=None, ge=0.001, allow_inf_nan=False)
    init_job: str | None = None
    timezone: str = "UTC"
    overlap: Literal["skip", "wait"] = "skip"
    misfire: Literal["skip", "latest"] = "skip"
    lock_group: str | None = None
    enabled: bool = True

    @model_validator(mode="after")
    def timing(self):
        if (self.cron is None) == (self.interval is None):
            raise ValueError("choose cron or interval")
        try:
            zone = ZoneInfo(self.timezone)
            if self.cron is not None:
                next_cron(self.cron, datetime.now(zone))
        except (ZoneInfoNotFoundError, ValueError, KeyError, OverflowError) as exc:
            raise ValueError("invalid timezone, schedule or impossible date") from exc
        return self


class DaemonSettings(Settings):
    cpu: int | None = Field(default=None, ge=1)
    gpu: int | None = Field(default=None, ge=0)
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
    anonymous: str | None = None
    roles: dict[str, Role] = Field(default_factory=dict)
    tokens: dict[str, str] = Field(default_factory=dict)

    @field_validator("roles")
    @classmethod
    def valid_role_names(cls, roles):
        if any(not name.strip() for name in roles):
            raise ValueError("role names must not be blank")
        return roles


def valid_component_type(kind: str) -> bool:
    return kind not in {"step", "job", "task"} and bool(re.fullmatch(r"[\w-]+", kind))


class Workspace(Settings):
    root: str | None = None
    instance: str | None = Field(default=None, pattern=r"^[a-zA-Z0-9_][a-zA-Z0-9_.-]*$", max_length=128)
    state_root: str | None = None
    resource_dir: str = "resource"

    @field_validator("resource_dir")
    @classmethod
    def relative_resource_dir(cls, value):
        path = Path(value)
        if not value.strip() or not path.parts or path.is_absolute() or ".." in path.parts or "\x00" in value:
            raise ValueError("resource_dir must be a relative directory inside the workspace")
        return str(path)


class ApplicationConfig(Settings):
    workspace: Workspace = Field(default_factory=Workspace)
    profile: str | None = None
    app: dict[str, Any] = Field(default_factory=dict)
    schedules: dict[str, Schedule] = Field(default_factory=dict)
    presets: list[str] = Field(default_factory=list)
    plugins: list[str] = Field(default_factory=list)
    job_history_limit: int = Field(default=100, ge=0)
    skill: SkillConfig = Field(default_factory=SkillConfig)
    service: ServiceConfig = Field(default_factory=ServiceConfig)
    daemon: DaemonSettings = Field(default_factory=DaemonSettings)
    logging: LogSettings = Field(default_factory=LogSettings)
    access: Access = Field(default_factory=Access)
    components: dict[str, dict[str, Binding]] = Field(default_factory=dict)
    jobs: dict[str, JobConfig] = Field(default_factory=dict)

    @model_validator(mode="after")
    def names(self):
        for name in self.access.tokens:
            if not re.fullmatch(r"[a-zA-Z_][a-zA-Z0-9_]*", name):
                raise ValueError("invalid credential environment name")
        for name in self.jobs:
            if not re.fullmatch("[a-zA-Z][a-zA-Z0-9_]*", name) or name in {
                "start",
                "run",
                "daemon",
                "config",
                "plugins",
                "docs",
                "redoc",
            }:
                raise ValueError(f"invalid or reserved job {name}")
        for name in self.schedules:
            if not re.fullmatch(r"[\w-]+", name):
                raise ValueError(f"invalid schedule {name}")
        for key, names in self.components.items():
            if not valid_component_type(key) or not all(re.fullmatch(r"[\w-]+", x) for x in names):
                raise ValueError(f"invalid component: {key}")
        return self
