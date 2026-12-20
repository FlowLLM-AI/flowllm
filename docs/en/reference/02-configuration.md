# Configuration reference

[中文](../../zh/reference/02-configuration.md)

For a single override, use `flowdemo start service.port=8090`. To reuse the configuration, save the following as `app.yaml`. See the [full defaults](../../defaults.yaml).

```yaml
workspace_dir: .flowdemo-test
service:
  port: 8090
  mcp:
    prefix: flowdemo_
    jobs: [greet]
skill:
  language: zh
```

Choose one launch method in terminal A. The following uses the file. Command-line overrides take precedence.

```sh
flowdemo start config=app.yaml
```

Run these in the same directory in terminal B. An existing `FLOWLLM_URL` overrides the client address from the file.

```sh
flowdemo health_check config=app.yaml
flowdemo greet config=app.yaml name=Flow
flowdemo build_skill config=app.yaml --output skills/flowdemo/SKILL.md
```

MCP at `http://127.0.0.1:8090/mcp` exposes only `flowdemo_greet`. HTTP still serves `/greet` and `/languages`. Stop with `flowdemo daemon stop config=app.yaml`.

## Configuration sources

The application selects Python modules with `modules`. YAML refers to names declared by `@register`. For example, `backend: greet_step` selects a step and `greeter: default` points to an instance. Module paths are not configuration fields.

| Preset | Loaded when | Jobs added |
| --- | --- | --- |
| [default.yaml](../../../flowllm/builtin/config/default.yaml) | All applications | `version`, `help`, `health_check`, `build_skill` |
| [operations.yaml](../../../flowllm/builtin/config/operations.yaml) | Selected with `presets: [operations]` | `manage_jobs`, `machine_status`, `manage_components`, `manage_plugins` |
| [managed.yaml](../../../flowllm/builtin/config/managed.yaml) | Automatically in managed mode | `manage_task`, `manage_service` |

Of the built-in jobs, only `version`, `help`, `health_check`, and `build_skill` are published by default.

The [loader](../../../flowllm/config/loader.py) merges these sources in order. Later values win. Dictionaries merge recursively and lists replace earlier lists in full.

1. Framework defaults.
2. Operations and application presets in the order specified by `presets`.
3. `managed.yaml` in managed mode.
4. Application defaults from `AppSpec.defaults`.
5. `application_defaults` from enabled plugins. Job names must be unique, as must instance names within a component type.
6. Application constructor arguments or CLI settings from `config=file` and explicit overrides. Command-line overrides take precedence over the file.

The loader takes `presets` from explicit overrides, then application defaults, then framework defaults. An explicit `[]` clears inherited presets. It selects `plugins` from the merged configuration. Unknown fields are rejected.

The configuration models supply field defaults. Presets declare jobs, components and overrides. Regenerate the reference from the repository root with `python -m flowllm.config > docs/defaults.yaml`. Duplicate YAML keys report the file and line. The CLI reports field paths such as `service.porrt` for an unknown option and `service.port` for an invalid port. The `machine_status.sections` role setting accepts only [known sections](03-builtin-jobs.md). Help and MCP list the permitted subset.

## Application and skills

| Field | Default | Meaning |
| --- | --- | --- |
| `workspace_dir` | `null` | Defaults to `.<app_name>` under the launch directory. Relative workspace paths resolve from the launch directory. |
| `resource_dir` | `resource` | Directory relative to the workspace. With `data/feeds`, both application and Task contexts resolve `paths.resource` to `<workspace_dir>/data/feeds`. Absolute paths and `..` are rejected. |
| `presets`, `plugins` | `[]` | Preset names and enabled plugin names |
| `timezone` | `UTC` | Cron time zone, such as `Asia/Shanghai` |
| `job_history_limit` | `100` | Completed records retained per job. Set to 0 to keep none. |
| `skill.language` | `en` | Either `en` or `zh` |
| `skill.description` | Empty string | App purpose and trigger for the skill. A packaged translation can set `description`. |
| `skill.examples` | `{}` | JSON arguments by raw job name. Local generation validates them for CLI and MCP examples. Remote generation omits them. |
| `skill.templates` | `{}` | Introductions by application version and language. Set `AppSpec.skill_locales` in Python for packaged translations. See [Generate an agent skill](../getting-started/03-skill.md). |
| `components` | `{}` | `backend` and constructor arguments by component type and instance name |
| `jobs` | Merged from presets | Configure the fields below under each original job name |

## Job settings

These defaults apply to new jobs. Write each step as `{backend: implementation, option: value}`. Refer to dependencies by instance name.

FlowDemo already sets `enable_serve: true` for `greet` and `languages`. Explicitly publish new jobs. Without credentials, only local clients can call published jobs that permit anonymous access. Once authentication is enabled, even jobs with `requires_auth=false` require a token.

| Field under `jobs.<name>` | Default | Meaning |
| --- | --- | --- |
| `backend` | `base` | Built-in options include `base`, `stream`, `cron`, and `background` |
| `description`, `description_zh` | Empty string | Tool description and Chinese skill description |
| `enabled` | `true` | Allow execution. Disabled jobs still need valid definitions. |
| `enable_serve` | `false` | Allow publication through the service |
| `requires_auth` | `false` | Block anonymous calls when no token is configured |
| `parameters` | `null` | JSON Schema for a dictionary request. Omit when any step declares `input_model`. |
| `steps` | `[]` | Non-cron jobs require a nonempty list of steps |
| `init_steps`, `cron_steps` | `[]` | Cron initialization is optional. Scheduled steps are required. |
| `cron` | `null` | Cron expression, such as `"0 9 * * *"` |
| `interval` | `1` | Seconds to wait after a successful background run. Must be positive. |
| `lock_group` | `null` | Mutual exclusion group for scheduling. Defaults to the job name. |
| `cancellable` | `false` | Allow cancellation. Stream and background jobs allow it by default. |

Start job names with an ASCII letter, followed by letters, digits, or underscores. Avoid collisions with `start`, `daemon`, `plugins`, `docs`, `redoc`, and the MCP path.

## Service, roles, and environment variables

| Field | Default | Meaning |
| --- | --- | --- |
| `service.host` / `service.port` | `127.0.0.1` / `8080` | Listen address and port |
| `service.jobs` | `null` | Shared job allowlist for HTTP and MCP |
| `service.token_env` | `FLOWLLM_TOKEN` | Environment variable holding the administrator token. The CLI reads it too. |
| `service.mcp.enabled` / `service.mcp.path` | `true` / `/mcp` | Whether to mount MCP and where |
| `service.mcp.prefix` | Empty string | Prepend directly to the job name. Use letters, digits, underscores, dots, and hyphens. The resulting name can have at most 128 characters. |
| `service.mcp.jobs` | `null` | Additional filter for MCP |
| `access.tokens` | `{}` | Map token environment variable names to roles |
| `access.roles` | `{}` | Each role’s `jobs` lists visible jobs and can restrict `actions`, `targets`, and `sections` |

In both allowlists, `null` adds no restriction and `[]` hides every job. Use **original job names** for allowlists, roles, and permissions. Publication requires `enabled`, `enable_serve`, allowlist membership, and role access. MCP publishes only `base` jobs and excludes `manage_service`.

`FLOWLLM_URL` overrides the CLI destination and leaves the listener unchanged. For wildcard listeners (`0.0.0.0` or `::`), the CLI defaults to loopback and a locally generated skill uses that address. A remotely generated skill omits the address. See [example.env](../../../example.env).

Once any token is configured, every HTTP job request and MCP connection needs a valid bearer token, including `help` and `health_check`. See [Deployment and authentication](../operations/01-deployment.md).

`targets` refers to job names for `manage_jobs`, task types for `manage_task`, plugin names for `manage_plugins`, and `kind.name` (for example, `machine.default`) for `manage_components`. Use `sections` to restrict `machine_status`. Omitted filters add no restriction.

## CLI environment

Since 0.4.5, service startup, local one-off jobs and remote CLI calls search the current directory and up to five parents for the nearest `.env`. Run these commands only in trusted directories. Importing the Python SDK leaves the environment unchanged. Separate curl and MCP clients must supply their own credentials.

Use one `KEY=value` per line. Blank lines, comments, single or double quotes and an optional `export ` prefix are supported. Values are literal. There is no variable expansion or command execution. Keep secrets out of command arguments, YAML and version control.

The highest priority belongs to an explicit `--env-file` override, followed by the initial process environment, the discovered `.env` and application defaults. An explicit file must exist. Settings such as `service.port=8090` still override YAML as usual.

```sh
flowdemo start --env-file private.env service.port=8090
```

The daemon keeps the launch directory, selected paths, original environment and merged startup settings. Worker restarts reread the same paths. If no file was found, the daemon checks `.env` in the launch directory on restart. Removing a variable drops its file value for the next worker. See [restarts and token rotation](../operations/01-deployment.md).

## Daemon and logs

| Field | Default | Meaning |
| --- | --- | --- |
| `daemon.max_running` / `daemon.max_queued` | 8 / 100 | Maximum concurrent tasks and additional queued tasks |
| `daemon.history_limit` | 1000 | Maximum eligible completed task records retained during cleanup |
| `daemon.retention_days` / `daemon.failure_days` | 7 / 30 | Retention in days for regular terminal records and failures |
| `daemon.dedup_days` | 30 | Request-key retention period. Expired keys for deleted tasks can be removed. |
| `daemon.cleanup_interval` | 21600 | Automatic cleanup interval in seconds |
| `daemon.drain_timeout` / `daemon.startup_timeout` | 15 / 45 | Worker shutdown and startup timeouts in seconds |
| `logging.level` | `INFO` | `DEBUG`, `INFO`, `WARNING`, `ERROR` |
| `logging.max_file_mb` / `logging.backup_count` | 50 / 5 | Per-file size limit and number of rotated application logs |
| `logging.total_limit_mb` / `logging.task_retention_days` | 1024 / 7 | Total log size threshold for cleanup and retention in days for task logs |

[Configuration models and validation](../../../flowllm/schema/config.py) · [Built-in jobs and parameters](03-builtin-jobs.md) · [Documentation](../index.md)
