# Deployment and service management

[中文](../../zh/guide/deployment.md)

Use [the published package](../start/quickstart.md) to deploy FlowLLM. The commands beginning with `flowdemo` require the separate [source example](../start/quickstart.md#install-from-source-and-try-flowdemo). Both apps default to port 8080. Stop the active instance from its launch directory before switching.

Each workspace instance has one daemon supervising the service worker and managed tasks.

Start the daemon on Linux or macOS. A Windows CLI can connect to the service using `--url`.

![ServiceManager replaces the worker while TaskManager keeps the running task under the same task ID and PID.](../../figure/runtime.svg)

## Choose a service command

Choose one row for the default port. Start in terminal A and call from terminal B. The [interface guide](../reference/interfaces.md) also covers the in-process SDK.

| Terminal A | Terminal B | Default workspace | MCP tools |
| --- | --- | --- | --- |
| `flowllm start` | `flowllm version` | `.flowllm/` | `version`, `health_check`, `help` |
| `flowdemo start` | `flowdemo greet name=Flow` | `.flowdemo/` | `greet`, `languages`, `version`, `help`, `health_check` |

## Startup options and client addresses

| Startup option | Default | Purpose |
| --- | --- | --- |
| `service.host` | `127.0.0.1` | Listener address. Access from another machine requires authentication |
| `service.port` | `8080` | Port shared by CLI, HTTP and MCP, from 1 to 65535 |
| `workspace.root` | `.flowdemo/` | Service state, relative to the launch directory |
| `config` | `default` | Select a file with `config=app.yaml` |
| `service.mcp.enabled` | `true` | Set to `false` to disable MCP while retaining CLI and HTTP |
| `service.mcp.path` | `/mcp` | Path for MCP clients |
| `service.mcp.prefix` | Empty | Prefix MCP tools only. CLI and HTTP keep the original name |
| `service.token_env` | `FLOWDEMO_TOKEN` | Token variable on the server |

For example, stop the previous service and use port 8090 in terminal A.

```sh
# Optional overrides. This example changes only the port.
flowdemo start service.host=127.0.0.1 service.port=8090 workspace.root=.flowdemo
```

In terminal B, set `FLOWDEMO_URL` to the service root without `/mcp` or a job name. This changes the client destination only.

```sh
export FLOWDEMO_URL=http://127.0.0.1:8090
flowdemo health_check
flowdemo greet name=Flow
```

MCP now connects to `http://127.0.0.1:8090/mcp`. Send HTTP requests to `http://127.0.0.1:8090/jobs/greet`. Before returning to the defaults, run `flowdemo daemon stop` from the launch directory and `unset FLOWDEMO_URL` on the client.

## When a token is required

The default listener is `http://127.0.0.1:8080`. When `FLOWDEMO_TOKEN` is set, every remote call including a health check requires a valid token. External listeners and web access require a token.

Generate a private value with `openssl rand -hex 32`. Use it in both terminals. The CLI looks for `.env` in the launch directory. Keep secrets out of source control.

**Terminal A starts the service**

```sh
# Optional on loopback. Authentication is required for non-loopback listeners.
export FLOWDEMO_TOKEN="<same-private-token>"
flowdemo start service.host=127.0.0.1 service.port=8080
```

**Terminal B verifies CLI and HTTP**

```sh
export FLOWDEMO_TOKEN="<same-private-token>"
flowdemo greet name=Flow
curl -H "Authorization: Bearer $FLOWDEMO_TOKEN" --json '{"name":"Flow"}' http://127.0.0.1:8080/jobs/greet
```

For MCP, connect to `http://127.0.0.1:8080/mcp` with the Bearer token. A missing or incorrect token returns HTTP 401. The embedded SDK does not use service credentials.

For a remote server set `service.host=0.0.0.0` after configuring authentication. Clients should use the actual hostname through protected transport.

## Manage the FlowLLM service

Use `pip install flowllm` or the bundled application from the [source installation](../start/quickstart.md). The app name selects `FLOWLLM_TOKEN` and `FLOWLLM_URL`. Set credentials separately for each service.

### 1. Choose a workspace and port

If you followed the previous example, run `flowdemo daemon stop` in the launch directory to free the port. The curl example below assumes anonymous local access. If you keep authentication enabled, add `-H "Authorization: Bearer $FLOWLLM_TOKEN"` to curl.

```sh
flowllm start workspace.root=.flowllm service.host=127.0.0.1 service.port=8080
```

Run `flowllm health_check` and `flowllm version` in terminal B, or use `curl --json '{}' http://127.0.0.1:8080/jobs/version`. HTTP, SSE and MCP share a port.

| Location | Contents |
| --- | --- |
| `<workspace>/daemon/<instance>/state.db` | Task records, schedule pauses and maintenance state |
| `<workspace>/daemon/<instance>/endpoint.json` | Local management connection details. Restrict access and keep this file private. |
| `<workspace>/logs/<instance>/app.log` | Daemon and worker logs |
| `tasks/<task_id>.log` in the same log directory | Output from one task |

Use a unique `workspace.instance` for each daemon sharing a workspace. On one host allocate a different port to each service. Relative paths resolve from the launch directory. From the same directory in another terminal, run `flowllm daemon status`. Run `flowllm daemon stop` before continuing to the operations example.

### 2. Enable the management tools you need

Management jobs are private by default. Set the same `FLOWLLM_TOKEN` in the service and administrator terminals. Generate a temporary value with `openssl rand -hex 32`. Keep tokens out of configuration files and Git.

```sh
flowllm start jobs.manage_service.expose=true \
  jobs.machine_status.expose=true \
  jobs.manage_jobs.expose=true
```

**Administrator terminal**

```sh
flowllm health_check
flowllm manage_service action=status
flowllm machine_status 'sections=["cpu","memory","gpu"]'
flowllm manage_jobs action=list
```

Anyone holding the token can use all published actions. Keep management jobs hidden on an untrusted network and use local daemon commands instead.

### 3. Inspect and override a restart

Inspect the launch settings with `get_launch`. This example omits `cli_args` and `env` to reuse the last successful launch. Wait for `flowllm health_check` to report `ready=true` and a new `worker_id` before continuing.

```sh
flowllm manage_service action=get_launch
flowllm daemon restart
flowllm daemon status
```

To change the launch settings, review `get_launch` first. Each field replaces a complete group of values.

| Field on `restart` | Omitted | New mapping | `{}` |
| --- | --- | --- | --- |
| `cli_args` | Reuse launch arguments | Include every override you still need, such as `config`, port and job visibility | Clear CLI overrides |
| `env` | Reuse editable variables | Include every variable to retain. Keep masked values with `{"keep":true}` | Clear editable variables |

For example, sending only `cli_args.logging.level=INFO` drops `jobs.manage_service.expose=true` from the previous command. The remote `drain` call below would then fail. Restarts and recovery attempts reread the selected YAML. If preflight fails, the current worker keeps serving.

If the new port is busy after the old worker stops, a failed CLI override is discarded. A port set in YAML still applies on each retry. If retries run out, the service stays offline. Free the port or correct the YAML, then run `flowllm daemon restart` in the same workspace. Stop and start the daemon when moving workspaces.

The daemon fixes the editable variable names at launch. They include the original `service.token_env` and names the application declares in `launch_env`. A restart can select another token variable from that set. Current and previous token values stay masked in `get_launch`.

### 4. Drain and restart

Use terminal B with the same token.

```sh
WORKER_ID=$(flowllm health_check | python -c 'import json, sys; print(json.load(sys.stdin)["worker_id"])')
flowllm manage_service action=drain expected_worker_id="$WORKER_ID"
flowllm health_check
```

Allow time for state changes to propagate. Once drained, `alive` may stay true while `ready` becomes false. New application calls fail with HTTP 503 (`draining`). The worker still accepts `health_check`, `version`, `help`, and authorized management calls. Independent tasks can continue running. Maintenance state persists across worker restarts.

```sh
flowllm manage_service action=resume expected_worker_id="$WORKER_ID"
flowllm manage_service action=restart expected_worker_id="$WORKER_ID"
flowllm daemon status
```

Use `flowllm daemon status restart_id=ID` with the returned ID to check progress while HTTP is offline. When the service reconnects, confirm `ready=true` and a new `worker_id` with `flowllm health_check`. If you missed the response, check the worker ID before repeating a restart. Existing tasks keep their original environment.

### 5. Recover when HTTP is unavailable

Run from the service’s launch directory.

| Goal | Command |
| --- | --- |
| Check status | `flowllm daemon status` |
| Replace the worker | `flowllm daemon restart` |
| Stop the whole service | `flowllm daemon stop` |

For a custom workspace, repeat `workspace.root=...` or `config=app.yaml`. A worker restart leaves managed tasks running. Stopping the daemon ends its tasks. Independent manual tasks continue under their CLI.

[Management parameters](../reference/builtin-jobs.md)
