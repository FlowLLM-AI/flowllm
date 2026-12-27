# Built-in jobs and parameters

[中文](../../zh/reference/builtin-jobs.md)

FlowLLM and FlowDemo share a default port. If FlowDemo is still running, use `flowdemo daemon stop` in its launch directory or [select another port](../guide/deployment.md).

Install with `pip install flowllm`, or use the [source installation](../start/quickstart.md). Start `flowllm start` in terminal A and check the service in terminal B.

```sh
flowllm health_check
flowllm help
flowllm help name=version
flowllm version --json
```

CLI, HTTP and MCP report the server version. The embedded SDK reports the installed version. See [interfaces](interfaces.md) for requests and responses. Run `flowllm daemon stop` in the launch directory when finished.

## Built-in jobs at a glance

All apps load six jobs from [the framework defaults](https://github.com/agentscope-ai/ReMe/blob/ad7c0ddab389fd13e61849c92f5099cfaf4e6bb3/reme/app/builtin/config/default.yaml). A managed service adds `manage_service` and `manage_task` from [managed.yaml](https://github.com/agentscope-ai/ReMe/blob/ad7c0ddab389fd13e61849c92f5099cfaf4e6bb3/reme/app/builtin/config/managed.yaml). These eight jobs are independent of plugin selection.

Only `version`, `help` and `health_check` are public by default. See [deployment](../guide/deployment.md) before publishing any management job.

| Job | Step | Remote by default | Purpose |
| --- | --- | --- | --- |
| `version` | [VersionStep](https://github.com/agentscope-ai/ReMe/blob/ad7c0ddab389fd13e61849c92f5099cfaf4e6bb3/reme/app/steps/system/version.py) | Yes | Read the application version |
| `help` | [HelpStep](https://github.com/agentscope-ai/ReMe/blob/ad7c0ddab389fd13e61849c92f5099cfaf4e6bb3/reme/app/steps/system/help.py) | Yes | Discover tools and inputs |
| `health_check` | [HealthCheckStep](https://github.com/agentscope-ai/ReMe/blob/ad7c0ddab389fd13e61849c92f5099cfaf4e6bb3/reme/app/steps/system/health_check.py) | Yes | Check worker readiness |
| `manage_jobs` | [ManageJobsStep](https://github.com/agentscope-ai/ReMe/blob/ad7c0ddab389fd13e61849c92f5099cfaf4e6bb3/reme/app/steps/management/manage_jobs.py) | No | Manage executions and schedules |
| `manage_components` | [ManageComponentsStep](https://github.com/agentscope-ai/ReMe/blob/ad7c0ddab389fd13e61849c92f5099cfaf4e6bb3/reme/app/steps/management/manage_components.py) | No | Inspect components and dependencies |
| `manage_plugins` | [ManagePluginsStep](https://github.com/agentscope-ai/ReMe/blob/ad7c0ddab389fd13e61849c92f5099cfaf4e6bb3/reme/app/steps/management/manage_plugins.py) | No | Inspect enabled plugins |
| `manage_service` | [ManageServiceStep](https://github.com/agentscope-ai/ReMe/blob/ad7c0ddab389fd13e61849c92f5099cfaf4e6bb3/reme/app/steps/management/manage_service.py) | No | Manage the worker for this service |
| `manage_task` | [ManageTaskStep](https://github.com/agentscope-ai/ReMe/blob/ad7c0ddab389fd13e61849c92f5099cfaf4e6bb3/reme/app/steps/management/manage_task.py) | No | Manage independent tasks |

## Basic queries

| Job | Parameters | Example | What to read |
| --- | --- | --- | --- |
| `version` | None | `flowllm version` | `answer` contains the app version and `metadata.framework_version` the framework version |
| `help` | Optional `name` | `flowllm help name=version` | Without a name, list summaries. With a name, return the full `name`, `description` and `parameters` |
| `health_check` | None | `flowllm health_check` | `answer.ready`, `alive`, and `worker_id` |

## FlowLLM Machine plugin

The [Machine plugin](../guide/machine.md) adds `machine.machine_status`. To publish it locally, set the same private `FLOWLLM_TOKEN` in both terminals and run `flowllm start jobs.machine.machine_status.expose=true`. Then call `flowllm machine_status 'sections=["memory"]' --json` and inspect `answer.sections.memory.status`, `data`, `reason` and `sampled_at`. Choose one or more distinct names in `sections`.

`machine_status` accepts `system`, `cpu`, `memory`, `swap`, `gpu`, `disk` and `network`. Omit `sections` to request all sections. Add `--json` to CLI calls for the complete response including metadata.

## Management conventions

[Enable only the jobs you need](../guide/deployment.md). Each action has its own parameters. Inspect them with `flowllm help name=manage_jobs` after publication.

- For actions that accept `cursor`, page through results with `limit` (1–1000) and a string `cursor`. Read `answer.items` and pass `next_cursor` to the next request until it becomes `null`.
- Get `expected_worker_id` from a fresh `health_check` call. If the worker changed, check the state before retrying.
- Concurrent restarts for the same job share a single timer replacement. A later request restarts the timers again.
- The scheduler reuses unfinished tasks when schedule name, task name and validated parameters match.

If the first page returns `next_cursor="2"`, pass `cursor=2` directly. For `manage_task action=list`, pass the `task-` cursor unchanged with the same filters. Refresh the first page to see new submissions.

```sh
flowllm manage_jobs action=list limit=2
flowllm manage_jobs action=list limit=2 cursor=2
```

## manage_jobs

`flowllm manage_jobs action=history name=version limit=5` returns the five most recent `version` executions on the current worker.

| `action` | Other required fields | Optional fields and defaults | Result or behavior |
| --- | --- | --- | --- |
| `list` | — | `cursor`, `limit=50`, `state` | Filter jobs by state |
| `get` | `name` | — | Steps, schedule, and last execution |
| `running` | — | `name`, `cursor`, `limit=50` | In-progress executions |
| `history` | `name` | `cursor`, `limit=50`, `state`, `execution_id` | Recent executions of the specified job |
| `stats` | — | `name` | Run count, failure count, and mean duration |
| `pause` | `name`, `expected_worker_id` | — | Pause future scheduled runs |
| `resume` | `name`, `expected_worker_id` | — | Resume schedules |
| `cancel` | `name`, `expected_worker_id`, `execution_id` | — | Request cancellation and return `cancelling` |
| `restart` | `name`, `expected_worker_id` | — | Restart the job’s timers |

## manage_components

Set `jobs.builtin.manage_components.expose=true` and a service token to enable `flowllm manage_components action=health kind=machine name=default`. Use the component type and instance name together.

| `action` | Other required fields | Optional fields and defaults | Result or behavior |
| --- | --- | --- | --- |
| `list` | — | `kind` | Component type, instance name, backend, and startup state |
| `get` | `kind`, `name` | — | Component details and visible dependencies |
| `health` | `kind`, `name` | — | Component self-check result |
| `stats` | `kind`, `name` | — | Component metrics, or `unsupported` if unavailable |

## manage_plugins

After publishing `builtin.manage_plugins`, `flowllm manage_plugins action=list` shows the plugins loaded in this application. `flowllm plugin list` inspects local installations without starting an app.

| `action` | Other required fields | Optional fields and defaults | Result or behavior |
| --- | --- | --- | --- |
| `list` | — | — | Visible plugins enabled by this application |
| `get` | `name` | — | Distribution version, backends, dependencies and jobs |

## manage_service

Publish `builtin.manage_service` only for trusted service clients. `action=status` reports the active worker, tasks and resource summaries. Use local `flowllm daemon status` when HTTP is unavailable.

HTTP and MCP send the restart receipt before the daemon replaces the worker. The receipt identifies the target `worker_id`. Wait for that worker to become ready to confirm success.

Repeated `drain` or `resume` calls leave the requested state in place. An overlapping restart request returns `restart_in_progress` (HTTP 409). Keep the first receipt’s `restart_id` for status checks. Once it finishes, a new request can replace the worker again. Use `status` with `restart_id` to check the current restart or one recorded in the last 100 service events.

| `action` | Other required fields | Optional fields and defaults | Result or behavior |
| --- | --- | --- | --- |
| `status` | — | `restart_id` | Current status, optionally tracking one restart |
| `get_launch` | — | — | Effective CLI arguments, declared environment and masked secrets |
| `restart` | — | `expected_worker_id`, `env`, `cli_args` | Validate overrides and request worker replacement |
| `diagnose` | — | — | State, seconds since the last heartbeat, and recent events |
| `logs` | — | `cursor`, `limit=50`, `source=worker` | Application logs. Set `source` to `daemon` or `worker` |
| `history` | — | `cursor`, `limit=50` | Service lifecycle history |
| `drain` | `expected_worker_id` | — | Enter maintenance mode and pause new application requests |
| `resume` | `expected_worker_id` | — | Leave maintenance mode |

## manage_task

To manage tasks, enable `jobs.builtin.manage_task.expose=true` at startup with a service token. Anyone with the token can stop tasks and delete their records. `flowllm manage_task action=types` lists registered task types. Run a direct task using `task NAME` or submit one from a scheduled Step. [Task example](../concepts/tasks.md)

| `action` | Other required fields | Optional fields and defaults | Result or behavior |
| --- | --- | --- | --- |
| `types` | — | `name` | Input schema and direct invocation support |
| `list` | — | `name`, `cursor`, `limit=50`, `state` | List visible tasks by type and state |
| `get` | `task_id` | — | Progress, result, resources, errors, and origin |
| `logs` | `task_id` | `cursor`, `limit=50` | Task logs and truncation flag |
| `stop` | `task_id` | `grace_seconds=10` | Request a stop with a grace period of 0–60 seconds |
| `delete` | `task_id` | — | Delete eligible terminal records and logs |
| `cleanup` | `retention_days` | `name`, `limit=100`, `dry_run=true` | Filter by a positive number of days. Preview only by default. |
| `stats` | — | `name` | Count tasks by state |

Parameter definitions for [jobs, components, and plugins](https://github.com/agentscope-ai/ReMe/blob/ad7c0ddab389fd13e61849c92f5099cfaf4e6bb3/reme/app/schema/management.py), [services](https://github.com/agentscope-ai/ReMe/blob/ad7c0ddab389fd13e61849c92f5099cfaf4e6bb3/reme/app/schema/daemon.py), and [independent tasks](https://github.com/agentscope-ai/ReMe/blob/ad7c0ddab389fd13e61849c92f5099cfaf4e6bb3/reme/app/schema/task.py). [Documentation](../index.md)
