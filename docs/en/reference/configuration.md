# Configuration reference

[中文](../../zh/reference/configuration.md)

This example uses [FlowDemo from source](../start/quickstart.md#install-from-source-and-try-flowdemo). A plain `pip install flowllm` gives you the reference app and its [Machine settings](../guide/machine.md).

Save as `app.yaml`. This file extends [FlowDemo defaults](../../../examples/flowdemo/builtin/config/default.yaml). The [FlowLLM defaults](../../../flowllm/builtin/config/default.yaml) select the Machine plugin. Both apps share [framework defaults](https://github.com/agentscope-ai/ReMe/blob/main/app/src/builtin/config/default.yaml).

```yaml
extends:
  - default
workspace:
  root: .flowdemo-test
  resource_dir: inputs
  state_root: .flowdemo-run
  instance: demo-local
service:
  port: 8090
  mcp:
    prefix: demo_
  web:
    enabled: true
jobs:
  languages:
    expose: false
language: en
```

This file enables the web UI. Follow [the browser sign-in steps](../start/web.md) to set the same `FLOWDEMO_TOKEN` in both terminals before checking the configuration. Use `studio` and that token on port 8090 for this example.

```sh
flowdemo config check config=app.yaml
flowdemo config explain config=app.yaml --path workspace.resource_dir
flowdemo config explain config=app.yaml --path jobs.languages.expose
flowdemo start config=app.yaml
```

Open `http://127.0.0.1:8090/`. Run `flowdemo greet --url http://127.0.0.1:8090 name=Flow` in a second terminal. The MCP list includes `demo_greet` and three prefixed built-in jobs. `languages` is internal. Stop with `flowdemo daemon stop config=app.yaml`.

## Configuration sources

[FlowDemo](../../../examples/flowdemo/core/application.py) sets `defaults` to `flowdemo:builtin/config/default.yaml` and declares its static files in `web_assets`. The default selects `greeting`. Its [manifest](../../../examples/flowdemo/plugins/greeting/plugin.yaml) lists the modules that define registered classes under `backends`.

1. Without `config`, the framework reads the application default when present. A named file selects that file. Use `extends: [default]` inside it, or `config=default,app.yaml` on the command line, to build on the packaged default.
2. Configuration files combine plugin selections in order. A CLI list such as `plugins='["news"]'` replaces the selection. `plugins='[]'` selects no plugins. The framework resolves `requires` and loads each dependency once.
3. Framework defaults, plugin defaults, application files and CLI overrides apply in order. Mappings merge recursively. Lists replace previous lists. Duplicate YAML keys fail validation. Use the same short name to configure an existing declaration, such as `languages`, `manage_service` or `news_report`.
4. `config check` validates wiring, credentials and selected resources without starting the service. `config explain` reports exposed jobs, schedules and the origin of a requested path.

`FlowLLMApp` and its subclass `FlowDemo` both use `RuntimeConfig` by default. Steps read the resolved configuration through `ctx.config`. Independent tasks receive the inputs selected by the application in `ctx.inputs`. Use `flowdemo help name=languages` to see the owner in `full_name`.

For application-specific fields, subclass `RuntimeConfig` and set `config_model` on your `FlowLLMApp` subclass. For extra shared paths, extend `Workspace` and use that type for the configuration's `workspace` field. Keep provider options in `components.<type>.<name>.settings`. Each component validates them with `settings_model` and reads them through `self.settings`.

## Configuration fields

| Setting | Meaning |
| --- | --- |
| `language` | Select English or Chinese help with `en` or `zh` |
| `workspace` | Shared paths and service identity. Set `root`, `resource_dir`, `state_root` and `instance` |
| `components` | Instances grouped by component type. Use `backend`, `settings` and `refs` |
| `jobs` | Declare ordered `steps`, bilingual descriptions and request `defaults` |
| `enabled` | Turn a job or schedule on or off |
| `expose` | Publish a job through local and remote CLI, HTTP and MCP. Default is true |
| `cancel_on_disconnect` | Cancel a job if the client disconnects. Default is true |
| `lock_group` | Jobs in a group share a lock. A manual call returns `busy` if occupied, a scheduled call waits |
| `job_history_limit` | Completed executions retained per job on this worker. Default 100 |
| `schedules` | Set `job` and `params`. Choose `cron` or `interval_seconds`, use `wake_on` for events, or combine a single clock with events |
| `on_start` | Set to `true` to run once with the schedule parameters or name an initialization job to run with an empty request |
| `coalesce_seconds` | Combine notifications during this window. Default 0 seconds. See the [event example](../concepts/jobs.md) |

A request model supplies field types, constraints and defaults. A job can override values in `defaults`. For example, add this to the existing `jobs` mapping to change the greeting for calls without a name.

```yaml
greet:
  defaults:
    name: Lin
```

A configuration value such as `${NAME}` reads the launch environment. A missing variable fails preflight. Use `${NAME:-fallback}` for a value that may be missing or empty. Keep secret values in the environment.

## Service, workspace and web

- `service.host` and `service.port` default to `127.0.0.1:8080`. Authenticate before binding to other machines. Every client with the correct token can call all published jobs. A token cannot expose an internal job.
- `service.mcp.enabled` defaults to true. `service.mcp.path` defaults to `/mcp`. A prefix changes only the MCP tool names.
- `service.web.enabled` requires a token and registered assets with an `index.html` file. The browser uses Basic authentication with username `studio`. HTTP and MCP use Bearer authentication.
- `workspace.root` holds application data. `workspace.resource_dir` defaults to `resource` and must stay under the root. The example stores resources in `.flowdemo-test/inputs`.
- `workspace.state_root` holds daemon state and logs. It defaults to `workspace.root`. Give each service its own `workspace.instance`. The example writes logs to `.flowdemo-run/logs/demo-local`.
- Relative values for `root` and `state_root` resolve from the launch directory. Omit either field or use `null` for its default. Empty strings fail validation.

## CLI environment

The CLI reads `.env` from the launch directory. Importing the Python package alone does not load it.

Use one `KEY=value` per line. Blank lines, comments, single or double quotes and an optional `export ` prefix are supported. Values are literal. There is no variable expansion or command execution. Keep secrets out of command arguments, YAML and version control.

The highest priority belongs to an explicit `--env-file` override, followed by the initial process environment, the discovered `.env` and application defaults. An explicit file must exist. To try the next command, copy `example.env` from the repository root to `private.env` and set `FLOWDEMO_URL=http://127.0.0.1:8090` there. Use the same `--env-file private.env` option for client calls. Settings such as `service.port=8090` still override YAML as usual.

```sh
flowdemo start --env-file private.env service.port=8090
```

The daemon retains the original launch environment and CLI arguments. Restart can override declared environment variables and CLI settings. See [deployment](../guide/deployment.md) for preflight and recovery.

## Daemon and logs

| Field | Default | Meaning |
| --- | --- | --- |
| `daemon.history_limit` | 1000 | Maximum eligible completed task records retained during cleanup |
| `daemon.retention_days` / `daemon.failure_days` | 7 / 30 | Retention in days for regular terminal records and failures |
| `daemon.cleanup_interval` | 21600 | Automatic cleanup interval in seconds |
| `daemon.drain_timeout` / `daemon.startup_timeout` | 15 / 45 | Worker shutdown and startup timeouts in seconds |
| `logging.level` | `INFO` | `DEBUG`, `INFO`, `WARNING`, `ERROR` |
| `logging.max_file_mb` / `logging.backup_count` | 50 / 5 | Per-file size limit and number of rotated application logs |
| `logging.total_limit_mb` / `logging.task_retention_days` | 1024 / 7 | Total log size threshold for cleanup and retention in days for task logs |

[Configuration models and validation](https://github.com/agentscope-ai/ReMe/blob/main/app/src/schema/config.py)
