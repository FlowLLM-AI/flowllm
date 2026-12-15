# Deployment and service management

[中文](../../zh/operations/01-deployment.md)

On Linux and macOS, each managed workspace has one daemon. It supervises the service worker and independent task processes separately.

![ServiceManager replaces the worker while TaskManager keeps the running task under the same task ID and PID.](../../figure/runtime.svg)

## 1. Choose a workspace and port

```sh
flowllm start workspace_dir=.flowllm service.host=127.0.0.1 service.port=8080
```

The service listens locally by default. One worker serves HTTP, SSE, and MCP on the same port. Embedded applications can skip this command.

| Location | Contents |
| --- | --- |
| `<workspace>/daemon/state.db` | Tasks, deduplication records, schedule pauses, and maintenance state |
| `<workspace>/daemon/endpoint.json` | Local management connection details. Restrict access and keep this file private. |
| `<launch-dir>/logs/<app>-<workspace-hash>/app.log` | Daemon and worker logs |
| `tasks/<task_id>.log` in the same log directory | Output from one task |

Give each instance its own private workspace and port. Relative paths resolve from the launch directory. From the same directory in another terminal, run `flowllm daemon status`. Run `flowllm daemon stop` before continuing to the operations example.

## 2. Enable the management tools you need

Management jobs are private by default. Set the same secret `FLOWLLM_TOKEN` for the service and administrator terminal through the environment or a secret manager. Keep credentials out of configuration files and Git. The command below adds three remote management tools. To try this locally, generate a temporary token with `openssl rand -hex 32` and set `FLOWLLM_TOKEN` to the same value in both terminals.

```sh
flowllm start 'presets=["operations"]' \
  jobs.manage_service.enable_serve=true \
  jobs.machine_status.enable_serve=true \
  jobs.manage_jobs.enable_serve=true
```

Check the configuration from the administrator terminal.

```sh
flowllm health_check
flowllm manage_service action=status
flowllm machine_status 'sections=["cpu","memory","gpu"]'
flowllm manage_jobs action=list
```

Configure authentication and protected transport for access from other hosts. Without a token, FlowLLM only binds to loopback and rejects anonymous management requests. Give agents that only check status a read-only role.

## 3. Grant read-only access

Save this alternative configuration as `reader.yaml`. Set `READER_TOKEN` for the service process. If you keep an administrator token, use distinct values. Stop the previous example and run `flowllm start config=reader.yaml`.

```yaml
presets: [operations]
jobs:
  machine_status:
    enable_serve: true
  manage_jobs:
    enable_serve: true
access:
  tokens:
    READER_TOKEN: reader
  roles:
    reader:
      jobs:
        help: {}
        health_check: {}
        machine_status: {sections: [memory]}
        manage_jobs: {actions: [get, list], targets: [health_check]}
```

On the reader’s client, set `FLOWLLM_TOKEN` to the reader token. Now `flowllm machine_status` returns memory only. An explicit CPU request is denied. Regular roles cannot receive `manage_service`. HTTP requests and MCP discovery use the same identity configuration.

## 4. Drain and restart

If you tried `reader.yaml`, stop that service with `flowllm daemon stop`, restart with the command in section 2, and restore the administrator token in the client terminal. Run `flowllm health_check` and copy `answer.worker_id` into the variable below. Use a new request key for each new maintenance operation.

```sh
WORKER_ID='replace-with-current-worker-id'
flowllm manage_service action=drain expected_worker_id="$WORKER_ID" request_key=maintain-1
flowllm health_check
flowllm manage_service action=resume expected_worker_id="$WORKER_ID" request_key=resume-1
```

Allow time for state changes to propagate. Once drained, `alive` may stay true while `ready` becomes false. New application calls fail with HTTP 503 (`draining`). The worker still accepts `health_check`, `version`, `help`, and authorized management calls. Independent tasks can continue running. Maintenance state persists across worker restarts.

```sh
flowllm manage_service action=restart expected_worker_id="$WORKER_ID" request_key=deploy-1
flowllm manage_service action=status
```

HTTP connections may drop briefly. Run `flowllm health_check` again when the service reconnects. After recovery, confirm `ready=true` and a new `worker_id`. You can also pass the returned `restart_id` to `status`. The daemon reuses the saved startup configuration for worker restarts. After changing an external config file or the process environment, stop and start the whole service.

## 5. Recover when HTTP is unavailable

Use the local management channel from the launch directory. Choose the operation you need.

| Goal | Command |
| --- | --- |
| Check status | `flowllm daemon status` |
| Replace the worker | `flowllm daemon restart request_key=recover-1` |
| Stop the whole service | `flowllm daemon stop` |

For a custom workspace, supply the same `workspace_dir=...` or `config=...`. Plan for long tasks before stopping. A graceful shutdown waits for active tasks to finish.

[Troubleshooting](02-observability.md) · [Management parameters](../reference/03-builtin-jobs.md) · [Documentation](../index.md)
