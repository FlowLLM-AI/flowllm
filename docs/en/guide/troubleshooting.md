# Monitoring and troubleshooting

[中文](../../zh/guide/troubleshooting.md)

Use the command for the application you started. The examples below use `flowllm`. For FlowDemo, try `flowdemo health_check` and `flowdemo help name=greet`. [Enable management jobs and configure credentials](deployment.md) for the administrative commands.

## Start with three checks

These checks assume `flowllm start` is running in terminal A. In terminal B use the default `http://127.0.0.1:8080`, or set `FLOWLLM_URL` if the port differs. When authentication is enabled, even health checks require `FLOWLLM_TOKEN`.

```sh
flowllm health_check
flowllm help
flowllm daemon status
```

`health_check` and `help` use HTTP. `daemon status` reads the local workspace, so run it in the launch directory on the service host. For a custom workspace, repeat the original `workspace.root=...` or `--config ...`.

| Symptom | Check first | Next step |
| --- | --- | --- |
| `already_running` at startup | An existing daemon in the same workspace | Check local status or use another workspace and port |
| Connection failed | Address, port, `FLOWLLM_URL`, and startup logs | Verify that the service is running and the client can reach it |
| `alive=true`, `ready=false` | The `drained` field in `manage_service action=status` | Confirm maintenance is complete and resume with the current worker ID |
| HTTP 401 / 403 | Credentials for the first status, role and action for the second | Check the server’s token variables and client identity |
| HTTP 404 or missing MCP tool | Check `help` and the connection’s tool list | Check enablement, allowlists, type, prefix, and permissions |
| Scheduled job didn’t run | The `schedules` field in `manage_jobs action=get` | Check the time zone, initialization, pause state, and scheduler |
| Task stays queued | The `tasks` field in `manage_service action=status` | Check running counts, capacity, and task progress |
| New command missing from the skill | Application, version, configuration, and `$cli_` references in the template | Rerun `build_skill` for the correct application |

A ready worker can still have a failed schedule. Check `manage_jobs action=get name=JOB` for `answer.schedules` and inspect each timer’s `state`, `error` and `next_run_at`. Worker logs keep their severity. Plain output defaults to `INFO`. A log page with `truncated=true` omits older data or part of a long line.

## Trace a call

| Identifier | Use it to |
| --- | --- |
| `request_id` | Connect nested calls within one request |
| `execution_id` | Find a job execution. Its history may include `failed_step` |
| `worker_id` | Check whether this is the original worker. Each instance keeps its own job history. |
| `task_id` | Query progress, results, and logs for an independent task across workers |
| `request_key` | Deduplicate a management operation using a caller-supplied key |

```sh
flowllm manage_service action=diagnose
flowllm manage_service action=logs source=worker limit=20
flowllm version
flowllm manage_jobs action=history name=version limit=5
flowllm manage_jobs action=stats name=version
```

If a step submitted work, get the ID from `metadata.task_ids`. If task management is enabled, use `manage_task action=get` to inspect `origin` and `result`. Read process output separately with `manage_task action=logs`.

## Interpret resource metrics

`machine_status` reports host-wide resources. `manage_service action=status` summarizes CPU and RSS for the daemon, worker, and task processes. For a single task, inspect `resources` in `manage_task action=get`.

```sh
flowllm machine_status 'sections=["cpu","memory","gpu","disk","network"]'
```

Check `sampled_at` and each section’s `status` and `reason`. Disk and network rates can be `null` on the first sample. Wait for the cache to refresh. CPU usage across a process tree may exceed 100%. GPU data depends on hardware and collection tools. Apple devices with unified memory may report only shared memory usage. Treat missing values as unknown.

## Subscribe to events in Python

```python
import asyncio
from flowllm import Application

async def report(event):
    print(event.type, event.origin["execution_id"])

async def main():
    async with Application() as app:
        app.events.subscribe("job.succeeded", report)
        await app.call("version")

asyncio.run(main())
```

Events include `job.started`, `job.succeeded`, `job.failed`, and `job.cancelled`. The `subscribe` method returns an unsubscribe function. Handlers may miss events if they time out or the bounded queue fills up. Check the task record to confirm the final result.

[Event dispatch source](../../../flowllm/core/events.py) · [Error codes](../reference/interfaces.md) · [Documentation](../index.md)
