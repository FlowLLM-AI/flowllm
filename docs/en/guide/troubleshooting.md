# Monitoring and troubleshooting

[中文](../../zh/guide/troubleshooting.md)

**`flowdemo: command not found` after installing FlowLLM?** The published package supplies `flowllm`. Install the [source example](../start/quickstart.md#install-from-source-and-try-flowdemo) for `flowdemo` and News. For missing metrics, [inspect the Machine job](machine.md) before enabling it.

Use the command for the application you started. The examples below use `flowllm`. For FlowDemo, try `flowdemo health_check` and `flowdemo help name=greet`. [Enable management jobs and configure credentials](deployment.md) for the administrative commands.

## Start with three checks

These checks assume `flowllm start` is running in terminal A. In terminal B use the default `http://127.0.0.1:8080`, or set `FLOWLLM_URL` if the port differs. When authentication is enabled, even health checks require `FLOWLLM_TOKEN`.

```sh
flowllm health_check
flowllm help
flowllm daemon status
```

`health_check` and `help` use HTTP. `daemon status` reads the local workspace, so run it in the launch directory on the service host. For a custom workspace, repeat the original `workspace.root=...` or `config=app.yaml`.

| Symptom | Check first | Next step |
| --- | --- | --- |
| `already_running` at startup | An existing daemon in the same workspace | Check local status or use another workspace and port |
| Connection failed | Address, port, `FLOWLLM_URL`, and startup logs | Verify that the service is running and the client can reach it |
| `alive=true`, `ready=false` | The `drained` field in `manage_service action=status` | Confirm maintenance is complete and resume with the current worker ID |
| HTTP 401 / 403 | Service token or operation denied | Check token settings and the operation |
| HTTP 404 or missing tool | Check `help` and the tool list | Verify plugin selection, `enabled`, `expose` and MCP prefix |
| Scheduled job didn’t run | The `schedules` field in `manage_jobs action=get` | Check the time zone, initialization, pause state, and scheduler |
| Task did not run | Check `last_run.task_ids` and worker logs | Verify the schedule and daemon connection |
| Skill examples no longer match | Inspect `help name=greet` | Edit the guide and reload the agent |

A ready worker can still have a failed schedule. Check `manage_jobs action=get name=JOB` for `answer.schedules` and inspect each timer’s `state`, `error` and `next_run_at`. Worker logs keep their severity. Plain output defaults to `INFO`. A log page with `truncated=true` omits older data or part of a long line.

## Trace a call

| Identifier | Use it to |
| --- | --- |
| `request_id` | Connect nested calls within one request |
| `execution_id` | Find a job execution. Its history may include `failed_step` |
| `worker_id` | Check whether this is the original worker. Each instance keeps its own job history. |
| `task_id` | Query progress, results, and logs for an independent task across workers |
| `restart_id` | Track a worker replacement with `daemon status` |

```sh
flowllm manage_service action=diagnose
flowllm manage_service action=logs source=worker limit=20
flowllm version --json
flowllm manage_jobs action=history name=version limit=5 --json
flowllm manage_jobs action=stats name=version
```

Copy `execution_id` from the `version` response’s `metadata` and find that ID under `answer.items` in the history response. If the worker may have restarted, compare `metadata.worker_id` in the two responses first.

If a step submitted work, get the ID from `metadata.task_ids`. If task management is enabled, use `manage_task action=get` to inspect `origin` and `result`. Read process output separately with `manage_task action=logs`.

## Interpret resource metrics

`machine_status` reports host-wide resources. `manage_service action=status` summarizes CPU and RSS for the daemon, worker, and task processes. For a single task, inspect `resources` in `manage_task action=get`.

The default service hides `machine_status`. If the earlier service is still running, stop it with `flowllm daemon stop` in its launch directory. Set the same `FLOWLLM_TOKEN` in both terminals. Start a local service in terminal A with host metrics enabled.

```sh
flowllm start jobs.machine_status.expose=true
```

In terminal B, use the same launch directory to sample the host and stop the service when done.

```sh
flowllm machine_status 'sections=["cpu","memory","gpu","disk","network"]'
flowllm daemon stop
```

Check `sampled_at` and each section’s `status` and `reason`. Disk and network rates can be `null` on the first sample. Wait five seconds before sampling again. If `reason` is `counters_unavailable`, the network section reports `unavailable` and the disk section reports `partial` when capacity is still readable. CPU usage across a process tree may exceed 100%. GPU data depends on hardware and collection tools. Apple devices with unified memory may report only shared memory usage. Treat missing values as unknown.

## Subscribe to events in Python

```python
import asyncio
from flowllm import FlowLLMApp

async def report(event):
    print(event.type, event.origin["execution_id"])

async def main():
    async with FlowLLMApp(plugins=[]) as app:
        app.events.subscribe("job.succeeded", report)
        await app.call("version")

asyncio.run(main())
```

Events include `job.started`, `job.succeeded`, `job.failed`, and `job.cancelled`. The `subscribe` method returns an unsubscribe function. Handlers may miss events if they time out or the bounded queue fills up. Check the task record to confirm the final result.

[Event dispatch source](https://github.com/agentscope-ai/ReMe/blob/main/app/src/core/events.py) · [Error codes](../reference/interfaces.md)
