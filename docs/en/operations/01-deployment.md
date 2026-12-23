# Deployment and service management

[中文](../../zh/operations/01-deployment.md)

Run `flowdemo start` to serve FlowDemo, or `flowllm start` for the built-in application. Each workspace has one daemon supervising the service worker and independent tasks. Stop any app already using port 8080 before starting another.

![ServiceManager replaces the worker while TaskManager keeps the running task under the same task ID and PID.](../../figure/runtime.svg)

## Choose a service command

Choose one row for the default port. Start in terminal A and call from terminal B. The [interface guide](../reference/01-api.md) also covers the in-process SDK.

| Terminal A | Terminal B | Default workspace | MCP tools |
| --- | --- | --- | --- |
| `flowdemo start` | `flowdemo greet name=Flow` | `.flowdemo/` | `greet`, `languages` |
| `flowllm start` | `flowllm version` | `.flowllm/` | `version`, `health_check`, `help`, `build_skill` |

## Startup options and client addresses

| Startup option | Default | Purpose |
| --- | --- | --- |
| `service.host` | `127.0.0.1` | Listener address. Access from another machine requires authentication |
| `service.port` | `8080` | Port shared by CLI, HTTP and MCP, from 1 to 65535 |
| `workspace.root` | `.flowdemo/` | Service state, relative to the launch directory |
| `--config` | Optional | Load YAML with `--config app.yaml`. Command-line overrides take precedence |
| `service.mcp.enabled` | `true` | Set to `false` to disable MCP while retaining CLI and HTTP |
| `service.mcp.path` | `/mcp` | Path for MCP clients |
| `service.mcp.prefix` | Empty | Prefix MCP tools only. CLI and HTTP keep the original name |
| `service.token_env` | `FLOWLLM_TOKEN` | Name of the environment variable holding the administrator token. The CLI reads this variable too |

For example, stop the previous service and use port 8090 in terminal A.

```sh
# Optional overrides. This example changes only the port.
flowdemo start service.host=127.0.0.1 service.port=8090 workspace.root=.flowdemo
```

In terminal B, set `FLOWLLM_URL` to the service root without `/mcp` or a job name. This changes the client destination only.

```sh
export FLOWLLM_URL=http://127.0.0.1:8090
flowdemo health_check
flowdemo greet name=Flow
```

MCP now connects to `http://127.0.0.1:8090/mcp`. Send HTTP requests to `http://127.0.0.1:8090/jobs/greet`. Before returning to the defaults, run `flowdemo daemon stop` from the launch directory and `unset FLOWLLM_URL` on the client.

## When a token is required

The default listener is `http://127.0.0.1:8080` on this machine. No token is needed until you set `FLOWLLM_TOKEN` on the server or configure role tokens. Then every remote request, including health checks, needs a valid token. The CLI reads it from the environment. HTTP and MCP use Bearer authentication. Binding to a non-loopback address requires authentication.

For a local test, generate one value with `openssl rand -hex 32` and use that same value in both terminals. Replace the placeholders below. You can also put a `.env` in a trusted launch directory. See [environment precedence](../reference/02-configuration.md). Keep tokens out of YAML, skills and Git.

**Terminal A starts the service**

```sh
# Optional on loopback. Authentication is required for non-loopback listeners.
export FLOWLLM_TOKEN="<same-private-token>"
flowdemo start service.host=127.0.0.1 service.port=8080
```

**Terminal B verifies CLI and HTTP**

```sh
export FLOWLLM_TOKEN="<same-private-token>"
flowdemo greet name=Flow
curl -H "Authorization: Bearer $FLOWLLM_TOKEN" --json '{"name":"Flow"}' http://127.0.0.1:8080/jobs/greet
```

In your MCP client, select Streamable HTTP, connect to `http://127.0.0.1:8080/mcp` and supply the same Bearer token. A missing or invalid token returns HTTP 401. Restricted users see only authorized tools. The embedded SDK runs outside service authentication.

For other machines, configure credentials before running `flowdemo start service.host=0.0.0.0 service.port=8080`. Clients use a reachable hostname or IP, preferably through an HTTPS reverse proxy. The wildcard address is for binding only. After rotating a token in `.env`, run `flowdemo daemon restart request_key=rotate-1` in the launch directory. Use a fresh key for each new operation. If the shell exported the same variable, unset it and start the daemon again. To restore anonymous loopback access, stop the daemon and clear file, shell and role credentials before starting again.

## Manage the built-in service

### 1. Choose a workspace and port

If you followed the previous example, run `flowdemo daemon stop` in the launch directory to free the port. The curl example below assumes anonymous local access. If you keep authentication enabled, add `-H "Authorization: Bearer $FLOWLLM_TOKEN"` to curl.

```sh
flowllm start workspace.root=.flowllm service.host=127.0.0.1 service.port=8080
```

Run `flowllm health_check` and `flowllm version` in terminal B, or use `curl --json '{}' http://127.0.0.1:8080/jobs/version`. HTTP, SSE and MCP share a port.

| Location | Contents |
| --- | --- |
| `<workspace>/daemon/<instance>/state.db` | Tasks, deduplication records, schedule pauses, and maintenance state |
| `<workspace>/daemon/<instance>/endpoint.json` | Local management connection details. Restrict access and keep this file private. |
| `<workspace>/logs/<instance>/app.log` | Daemon and worker logs |
| `tasks/<task_id>.log` in the same log directory | Output from one task |

Use a unique `workspace.instance` for each daemon sharing a workspace. On one host allocate a different port to each service. Relative paths resolve from the launch directory. From the same directory in another terminal, run `flowllm daemon status`. Run `flowllm daemon stop` before continuing to the operations example.

### 2. Enable the management tools you need

Management jobs are private by default. Set the same `FLOWLLM_TOKEN` in the service and administrator terminals. Generate a temporary value with `openssl rand -hex 32`. Keep tokens out of configuration files and Git.

```sh
flowllm start 'presets=["operations"]' \
  jobs.manage_service.exposure=http \
  jobs.machine_status.exposure=http \
  jobs.manage_jobs.exposure=http
```

**Administrator terminal**

```sh
flowllm health_check
flowllm manage_service action=status
flowllm machine_status 'sections=["cpu","memory","gpu"]'
flowllm manage_jobs action=list
```

Configure authentication and protected transport for access from other hosts. Without a token, FlowLLM only binds to loopback and rejects anonymous management requests. Give agents that only check status a read-only role.

### 3. Grant read-only access

Save the read-only role in `reader.yaml`. Set `READER_TOKEN` for the service process. If you keep an administrator token, use distinct values. Stop the previous example and run `flowllm start --config reader.yaml`.

```yaml
presets: [operations]
jobs:
  machine_status:
    exposure: tool
  manage_jobs:
    exposure: tool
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

### 4. Drain and restart

If you tried `reader.yaml`, stop that service with `flowllm daemon stop`, restart with the command in section 2, and restore the administrator token in the client terminal. Run the following commands from the service directory in the same administrator terminal. Keep the request key when retrying an operation.

```sh
WORKER_ID=$(flowllm health_check | python -c 'import json, sys; print(json.load(sys.stdin)["answer"]["worker_id"])')
RUN_ID=$(python -c 'import uuid; print(uuid.uuid4().hex)')
flowllm manage_service action=drain expected_worker_id="$WORKER_ID" request_key="drain-$RUN_ID"
flowllm health_check
```

Allow time for state changes to propagate. Once drained, `alive` may stay true while `ready` becomes false. New application calls fail with HTTP 503 (`draining`). The worker still accepts `health_check`, `version`, `help`, and authorized management calls. Independent tasks can continue running. Maintenance state persists across worker restarts.

```sh
flowllm manage_service action=resume expected_worker_id="$WORKER_ID" request_key="resume-$RUN_ID"
flowllm manage_service action=restart expected_worker_id="$WORKER_ID" request_key="restart-$RUN_ID"
flowllm daemon status
```

The local `daemon status` command works while the HTTP worker is restarting. Run `flowllm health_check` again when the service reconnects. After recovery, confirm `ready=true` and a new `worker_id`. You can also pass the returned `restart_id` to `status`. Worker restarts reuse startup settings and reread `.env` and the explicit override file. Invalid assignments, a missing override, invalid role credentials or loss of authentication abort the restart before the old worker stops. Running tasks retain their environment. Newly launched tasks use the updated values with service tokens removed. Changes to YAML, launch arguments or exported shell values require a full daemon restart.

### 5. Recover when HTTP is unavailable

Run from the service’s launch directory.

| Goal | Command |
| --- | --- |
| Check status | `flowllm daemon status` |
| Replace the worker | `flowllm daemon restart request_key="recover-$(python -c 'import uuid; print(uuid.uuid4().hex)')"` |
| Stop the whole service | `flowllm daemon stop` |

For a custom workspace, supply the same `workspace.root=...` or `--config ...`. Plan for long tasks before stopping. A graceful shutdown waits for active tasks to finish.

[Troubleshooting](02-observability.md) · [Management parameters](../reference/03-builtin-jobs.md) · [Documentation](../index.md)
