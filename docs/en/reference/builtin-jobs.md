# Built-in jobs and parameters

[中文](../../zh/reference/builtin-jobs.md)

In terminal A, start the built-in app on `http://127.0.0.1:8080`. If FlowDemo is running, stop it with `flowdemo daemon stop` or choose [another port](../guide/deployment.md).

```sh
# HTTP  http://127.0.0.1:8080
# MCP   http://127.0.0.1:8080/mcp
# Optional on loopback. Uncomment and replace the token to enable authentication.
# export FLOWLLM_TOKEN="<your-private-token>"

# Host and port are optional. For these defaults, run flowllm start.
flowllm start service.host=127.0.0.1 service.port=8080
```

Use terminal B to check readiness. Local calls need no token by default. Set `FLOWLLM_TOKEN` for an authenticated server.

```sh
# Optional. Override the service root if the host or port changed.
# export FLOWLLM_URL="http://127.0.0.1:8080"
# Required only for authenticated services. Use a valid token for this server.
# export FLOWLLM_TOKEN="<your-private-token>"

flowllm health_check
flowllm help
flowllm build_skill language=en --output skills/flowllm/SKILL.md
```

## Four ways to check the version

CLI, HTTP and MCP return the framework version on the server in terminal A. The SDK reports the version installed in the current Python environment.

### CLI

```sh
flowllm version
```

### HTTP

If authentication is enabled, add `-H "Authorization: Bearer $FLOWLLM_TOKEN"` to `curl`.

```sh
curl --json '{}' \
  "${FLOWLLM_URL:-http://127.0.0.1:8080}/jobs/version"
```

### MCP

Connect to `/mcp` over Streamable HTTP and call `version` with `{}`.

```python
import asyncio
import os
from fastmcp import Client

async def main():
    url = os.getenv("FLOWLLM_URL") or "http://127.0.0.1:8080"
    token = os.getenv("FLOWLLM_TOKEN") or None
    async with Client(url.rstrip("/") + "/mcp", auth=token) as client:
        result = await client.call_tool("version", {})
        print(result.structured_content["answer"])

asyncio.run(main())
```

### Python SDK

Run in process without a service or token.

```python
import asyncio
from flowllm import Application

async def main():
    async with Application() as app:
        result = await app.call("version")
        print(result.answer)

asyncio.run(main())
```

Before switching apps, run `flowllm daemon stop` from the launch directory. Use the command and application class for that app, as in the [FlowDemo examples](interfaces.md).

## Built-in jobs at a glance

The 10 built-in jobs use the `json` backend. [Presets](configuration.md) determine which jobs load. `flowllm help` lists the HTTP tools visible to the caller. `flowllm help name=manage_jobs` shows the parameters of a published tool.

| Job | Step | Source | Remote by default | Purpose |
| --- | --- | --- | --- | --- |
| `version` | [VersionStep](../../../flowllm/steps/system/version.py) | Default | Yes | Read the application version |
| `help` | [HelpStep](../../../flowllm/steps/system/help.py) | Default | Yes | Discover tools and inputs |
| `health_check` | [HealthCheckStep](../../../flowllm/steps/system/health_check.py) | Default | Yes | Check worker readiness |
| `build_skill` | [BuildSkillStep](../../../flowllm/steps/system/build_skill.py) | Default | Yes | Generate agent instructions |
| `machine_status` | [MachineStatusStep](../../../flowllm/steps/management/machine_status.py) | operations | No | Read host resources |
| `manage_jobs` | [ManageJobsStep](../../../flowllm/steps/management/manage_jobs.py) | operations | No | Manage executions and schedules |
| `manage_components` | [ManageComponentsStep](../../../flowllm/steps/management/manage_components.py) | operations | No | Inspect components and dependencies |
| `manage_plugins` | [ManagePluginsStep](../../../flowllm/steps/management/manage_plugins.py) | operations | No | Inspect enabled plugins |
| `manage_service` | [ManageServiceStep](../../../flowllm/steps/management/manage_service.py) | Managed | No | Manage the worker as an administrator |
| `manage_task` | [ManageTaskStep](../../../flowllm/steps/management/manage_task.py) | Managed | No | Manage independent tasks |

## Basic queries, skills, and machine status

| Job | Parameters | Example | What to read |
| --- | --- | --- | --- |
| `version` | None | `flowllm version` | `answer` contains the app version and `metadata.framework_version` the framework version |
| `help` | Optional `name` | `flowllm help name=version` | Each item in `answer` contains `name`, `description`, and `parameters` |
| `health_check` | None | `flowllm health_check` | `answer.ready`, `alive`, and `worker_id` |
| `build_skill` | Optional `language`, either `en` or `zh` | `flowllm build_skill language=en` | Read Markdown in `answer` or save it with `--output SKILL.md`. |
| `machine_status` | Optional `sections`, a nonempty array of unique strings | `flowllm machine_status 'sections=["memory"]'` | Under `answer.sections.memory`, check `status`, `data`, `reason`, and `sampled_at` |

`machine_status` accepts `system`, `cpu`, `memory`, `swap`, `gpu`, `disk`, and `network`. Omit the selection to request every permitted section. `--output` is a [CLI option](interfaces.md) shared by all jobs.

## Management conventions

[Enable the relevant jobs and credentials](../guide/deployment.md). Each of the 32 actions requires `action`. Optional fields default to `null` unless specified.

- For actions that accept `cursor`, page through results with `limit` (1–1000) and a string `cursor`. Read `answer.items` and pass `next_cursor` to the next request until it becomes `null`.
- Get `expected_worker_id` from a fresh `health_check` call. If the worker changed, check the state before retrying.
- The caller supplies `request_key`. Reuse it for retries of the same operation and create a fresh key for a new operation. Service, task, and schedule operations maintain separate deduplication records.

If the first page returns `next_cursor="2"`, pass `cursor=2` directly. For `manage_task action=list`, pass the `task-` cursor unchanged with the same filters. Refresh the first page to see new submissions.

```sh
flowllm manage_jobs action=list limit=2
flowllm manage_jobs action=list limit=2 cursor=2
```

## manage_jobs

`flowllm manage_jobs action=history name=version limit=5` returns the five most recent `version` executions on the current worker.

| `action` | Other required fields | Optional fields and defaults | Result or behavior |
| --- | --- | --- | --- |
| `list` | — | `cursor`, `limit=50`, `mode`, `state` | Filter jobs by mode or state |
| `get` | `name` | — | Steps, schedule, and last execution |
| `running` | — | `name`, `cursor`, `limit=50` | In-progress executions |
| `history` | `name` | `cursor`, `limit=50`, `state`, `execution_id` | Recent executions of the specified job |
| `stats` | — | `name` | Run count, failure count, and mean duration |
| `pause` | `name`, `expected_worker_id` | — | Pause future scheduled runs |
| `resume` | `name`, `expected_worker_id` | — | Resume schedules |
| `cancel` | `name`, `expected_worker_id`, `execution_id` | — | Request cancellation and return `cancelling` |
| `restart` | `name`, `expected_worker_id`, `request_key` | — | Restart the job’s timers |

## manage_components

The component type `kind` and instance name `name` identify a target. Select the operations preset, set `jobs.manage_components.expose=true`, and configure an administrator token. Then try `flowllm manage_components action=health kind=machine name=default`.

| `action` | Other required fields | Optional fields and defaults | Result or behavior |
| --- | --- | --- | --- |
| `list` | — | `kind` | Component type, instance name, backend, and startup state |
| `get` | `kind`, `name` | — | Component details and visible dependencies |
| `health` | `kind`, `name` | — | Component self-check result |
| `stats` | `kind`, `name` | — | Component metrics, or `unsupported` if unavailable |

## manage_plugins

With the operations preset, `jobs.manage_plugins.expose=true`, and an administrator token, `flowllm manage_plugins action=list` lists plugins loaded by the service. `flowllm plugins list` lists plugins discoverable in the local environment.

| `action` | Other required fields | Optional fields and defaults | Result or behavior |
| --- | --- | --- | --- |
| `list` | — | — | Visible plugins enabled by this application |
| `get` | `name` | — | Version, backends, visible jobs, and API version |

## manage_service

`flowllm manage_service action=status` returns service state, worker identity, a task summary, and resource statistics. With `jobs.manage_service.expose=true`, an agent with the administrator token can also call `manage_service` over MCP with `{"action":"status"}`. The local recovery command `flowllm daemon status` uses the workspace channel.

HTTP and MCP send the restart receipt before the daemon replaces the worker. The receipt identifies the target `worker_id`. Wait for that worker to become ready to confirm success.

| `action` | Other required fields | Optional fields and defaults | Result or behavior |
| --- | --- | --- | --- |
| `status` | — | `restart_id` | Current status, optionally tracking one restart |
| `restart` | `request_key` | `expected_worker_id` | Accept a restart and return `restart_id` and the target worker ID |
| `diagnose` | — | — | State, seconds since the last heartbeat, and recent events |
| `logs` | — | `cursor`, `limit=50`, `source=worker` | Application logs. Set `source` to `daemon` or `worker` |
| `history` | — | `cursor`, `limit=50` | Service lifecycle history |
| `drain` | `request_key`, `expected_worker_id` | — | Enter maintenance mode and pause new application requests |
| `resume` | `request_key`, `expected_worker_id` | — | Leave maintenance mode |

## manage_task

`flowllm manage_task action=types` lists visible task types. It returns an empty list if no types are registered. Roles with restricted access see only their own tasks of permitted types. An administrator can inspect all owners. See [Independent tasks](../concepts/tasks.md) for a runnable `counter` example.

| `action` | Other required fields | Optional fields and defaults | Result or behavior |
| --- | --- | --- | --- |
| `types` | — | `name` | Input schema and flags for direct submission and retries |
| `submit` | `name`, `request_key`, `args` | — | Provide `args` as an object. Returns `task_id`, `state`, and `reused` |
| `list` | — | `name`, `cursor`, `limit=50`, `state` | List visible tasks by type and state |
| `get` | `task_id` | — | Progress, result, resources, errors, and origin |
| `logs` | `task_id` | `cursor`, `limit=50` | Task logs and truncation flag |
| `stop` | `task_id` | `grace_seconds=10` | Request a stop with a grace period of 0–60 seconds |
| `retry` | `task_id`, `request_key` | — | Create a new task from a retryable failure |
| `delete` | `task_id` | — | Delete eligible terminal records and logs |
| `cleanup` | `retention_days` | `name`, `limit=100`, `dry_run=true` | Filter by a positive number of days. Preview only by default. |
| `stats` | — | `name` | Count tasks by state |

Parameter definitions for [jobs, components, and plugins](../../../flowllm/schema/management.py), [services](../../../flowllm/schema/daemon.py), and [independent tasks](../../../flowllm/schema/task.py). [Documentation](../index.md)
