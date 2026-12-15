# Monitoring and troubleshooting

[中文](../../zh/operations/02-observability.md)

Find the worker that received your request, then trace the execution. These examples use `flowllm` to connect to the framework service. For management commands, [enable the relevant jobs and configure access](01-deployment.md).

## Start with three checks

```sh
flowllm health_check
flowllm help
flowllm daemon status
```

The first command checks remote readiness. The second lists tools visible to the current HTTP caller. The third inspects the local workspace. When `FLOWLLM_URL` points to a remote host, run the third command on that host.

| Symptom | Check first | Next step |
| --- | --- | --- |
| `already_running` at startup | An existing daemon in the same workspace | Check local status or use another workspace and port |
| Connection failed | Address, port, `FLOWLLM_URL`, and startup logs | Verify that the service is running and the client can reach it |
| `alive=true`, `ready=false` | The `drained` field in `manage_service action=status` | Confirm maintenance is complete and resume with the current worker ID |
| HTTP 401 / 403 | Credentials for the first status, role and action for the second | Check the server’s token variables and client identity |
| HTTP 404 or missing MCP tool | Check `help` and the connection’s tool list | Check enablement, allowlists, type, prefix, and permissions |
| Scheduled job didn’t run | The `schedule` field in `manage_jobs action=get` | Check the time zone, initialization, pause state, and scheduler |
| Task stays queued | The `tasks` field in `manage_service action=status` | Check running counts, capacity, and task progress |
| New command missing from the skill | Application, version, configuration, and `$cli_` references in the template | Rerun `build skill` for the correct application |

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

[Event dispatch source](../../../flowllm/core/events.py) · [Error codes](../reference/01-api.md) · [Documentation](../index.md)
