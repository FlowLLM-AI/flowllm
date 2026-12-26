# Configuration reference

[中文](../../zh/reference/configuration.md)

Save as `app.yaml`. See the [generated defaults](../../defaults.yaml).

```yaml
workspace:
  root: .flowdemo-test
  instance: demo-local
service:
  port: 8090
  mcp: {prefix: demo_}
  web:
    enabled: true
    role: viewer
    read_only: true
    auth: {type: anonymous}
jobs:
  version: {expose: false}
skill:
  language: en
```

```sh
flowdemo config check --config app.yaml
flowdemo config explain --config app.yaml --role viewer --path jobs.version.expose
flowdemo start --config app.yaml
```

Open `http://127.0.0.1:8090/`. In a second terminal run `flowdemo greet --config app.yaml name=Flow`. The page can call `greet` and `languages`. MCP lists `demo_greet`, `demo_languages` and three prefixed built-ins. It omits `demo_version`. Stop with `flowdemo daemon stop --config app.yaml`.

## Configuration sources

Python declares `Application.modules`, `profiles` and package resources. YAML selects a declared `profile`, registered backends and installed plugins. `config check` validates dependencies, schedules, roles, credentials and assets without starting the service. `config explain` lists permitted jobs and reports the source of a setting without printing its value.

Precedence runs from framework defaults through managed and operations definitions, plugin defaults, application presets, application defaults, profile defaults, deployment YAML and CLI overrides. Mappings merge recursively. Lists, each named role and the credential mapping are replaced in full. Duplicate YAML keys fail. Worker restarts reuse the plan. Stop and start the service to switch YAML.

## Application and skills

```python
from flowllm import Application, AppSpec, Profile, Settings


class Options(Settings):
    model: str = "baseline"


class Demo(Application):
    spec = AppSpec("demo", "1", settings_model=Options)
    profiles = {"online": Profile(), "offline": Profile()}
```

`Demo(profile="offline", app={"model": "test"})` supplies `ctx.settings.model` to steps and tasks. Select additional modules with `Profile(modules=(training,))`. `AppSpec.defaults`, `Profile.defaults` and `AppSpec.presets` use package resources such as `flowdemo:default.yaml`.

Set `Profile.settings_model` to override `AppSpec.settings_model` for one profile. For example, an online service can require a model list while an offline service rejects that field. Workers and task processes validate `app` with the same model.

`workspace.root` defaults to `.<app>` under the launch directory. `workspace.resource_dir` defaults to `resource` inside that root. `workspace.instance` defaults to the application and hostname. Assign each daemon a unique ID on shared storage. `workspace.state_root` relocates `daemon/<instance>` and `logs/<instance>`. Outputs stay under `tasks/<type>/<id>` in the business root. Use a fresh instance when upgrading to 0.4.6. Unversioned databases are rejected.

`skill.language`, `skill.description`, `skill.examples` and `skill.templates` control [generated instructions](../guide/skill.md). `job_history_limit` defaults to 100 records per job in the current worker.

## Job settings

```yaml
jobs:
  report:
    mode: json
    effect: read
    expose: false
    steps: [{backend: version_step}]
schedules:
  morning:
    job: report
    cron: "0 9 * * 1-5"
    timezone: Asia/Shanghai
```

Steps and components use a registered `backend`, typed `settings` and named `refs`. Choose one input model or `parameters`. Jobs return `json` by default or `stream` for SSE. Set `enabled: false` to disable a job. Use `cancellable: true` for cancellable JSON jobs. Declare `effect: submit` and `tasks: [counter]` for [task submission](../concepts/tasks.md). Configure [schedules](../concepts/jobs.md) separately.

## Service, roles, and environment variables

Both `enabled` and `expose` default to `true`. Usually you only need to set a flag to `false`. `enabled` controls execution. `expose` controls access through the CLI, HTTP, Web and MCP. The server also checks the caller’s permissions.

| Job | YAML | CLI and HTTP | MCP |
| --- | --- | --- | --- |
| Ordinary | Omit both fields | JSON | Tool |
| Internal | `expose: false` | Hidden | Hidden |
| Disabled | `enabled: false` | Unavailable | Unavailable |
| Streaming | `mode: stream` | CLI lines or HTTP SSE | Hidden |

With `expose: false`, the SDK and scheduler can still run the job. The local `run JOB` command respects the flag. Setting `enabled: false` also stops internal execution. A schedule must target an enabled JSON job.

Built-in management jobs set `expose: false` in their presets. Override that setting to publish a specific job. For example, `jobs.manage_service.expose=true` lets administrators manage the service through the CLI, HTTP or MCP. Agents use the same permissions. See [Deployment](../guide/deployment.md).

Set `service.mcp.enabled: false` to disable MCP for the service. Configure its endpoint and tool names with `path` and `prefix`. Use authentication and protected transport when binding externally.

```yaml
service:
  token_env: FLOWLLM_TOKEN
  web:
    enabled: true
    role: viewer
    read_only: true
    auth: {type: basic, username: studio, password_env: STUDIO_PASSWORD}
access:
  anonymous: null
  roles:
    viewer:
      jobs: {greet: {}, languages: {}}
  tokens: {READER_TOKEN: viewer}
```

`service.token_env` selects the administrator token. Named tokens each have their own identity and grant a role. Without tokens, loopback uses `access.anonymous` if configured. The built-in public role grants four system queries. FlowDemo adds two greetings. With any token configured all service and MCP calls require bearer authentication. See [deployment](../guide/deployment.md).

Web is off by default. Declare packaged `AppSpec.web_assets` or a `service.web.static_dir` containing `index.html`. Basic authentication protects pages, assets and `POST /api/{job}`. Anonymous Web requires explicit loopback mode. A read-only role accepts explicit `read` JSON jobs and rejects management, submission and write operations. Application code must keep the data read-only.

`service.web.max_body_bytes` limits each `/api/` request to 1048576 bytes by default. To support target permissions in a custom step, declare `supports_targets = True` and check each target with `ctx.caller.allows(job, target=...)`.

## CLI environment

Service startup, local one-off jobs and remote CLI calls search the current directory and up to five parents for the nearest `.env`. Run these commands only in trusted directories. Importing the Python SDK leaves the environment unchanged. Separate curl and MCP clients must supply their own credentials.

Use one `KEY=value` per line. Blank lines, comments, single or double quotes and an optional `export ` prefix are supported. Values are literal. There is no variable expansion or command execution. Keep secrets out of command arguments, YAML and version control.

The highest priority belongs to an explicit `--env-file` override, followed by the initial process environment, the discovered `.env` and application defaults. An explicit file must exist. Settings such as `service.port=8090` still override YAML as usual.

```sh
flowdemo start --env-file private.env service.port=8090
```

The daemon keeps the launch directory, selected paths, original environment and merged startup settings. Worker restarts reread the same paths. If no file was found, the daemon checks `.env` in the launch directory on restart. Removing a variable drops its file value for the next worker. See [restarts and token rotation](../guide/deployment.md).

## Daemon and logs

| Field | Default | Meaning |
| --- | --- | --- |
| `daemon.cpu` / `daemon.gpu` | `null` | Optional capacity per daemon in declared task units |
| `daemon.max_running` / `daemon.max_queued` | 8 / 100 | Maximum concurrent tasks and additional queued tasks |
| `daemon.history_limit` | 1000 | Maximum eligible completed task records retained during cleanup |
| `daemon.retention_days` / `daemon.failure_days` | 7 / 30 | Retention in days for regular terminal records and failures |
| `daemon.dedup_days` | 30 | Request-key retention period. Expired keys for deleted tasks can be removed. |
| `daemon.cleanup_interval` | 21600 | Automatic cleanup interval in seconds |
| `daemon.drain_timeout` / `daemon.startup_timeout` | 15 / 45 | Worker shutdown and startup timeouts in seconds |
| `logging.level` | `INFO` | `DEBUG`, `INFO`, `WARNING`, `ERROR` |
| `logging.max_file_mb` / `logging.backup_count` | 50 / 5 | Per-file size limit and number of rotated application logs |
| `logging.total_limit_mb` / `logging.task_retention_days` | 1024 / 7 | Total log size threshold for cleanup and retention in days for task logs |

[Configuration models and validation](../../../flowllm/schema/config.py) · [Built-in jobs and parameters](builtin-jobs.md) · [Documentation](../index.md)
