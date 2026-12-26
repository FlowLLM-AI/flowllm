# Interfaces

[中文](../../zh/reference/interfaces.md)

**Terminal A** starts the service. Leave it running. With the defaults you can also run `flowdemo start`.

```sh
# HTTP  http://127.0.0.1:8080
# MCP   http://127.0.0.1:8080/mcp
# Optional on loopback. Uncomment and replace the token to enable authentication.
# export FLOWLLM_TOKEN="<your-private-token>"

# Host and port are optional. For these defaults, run flowdemo start.
flowdemo start service.host=127.0.0.1 service.port=8080
```

The default listener is `http://127.0.0.1:8080` on this machine. No token is needed until you set `FLOWLLM_TOKEN` on the server or configure role tokens. Then every remote request, including health checks, needs a valid token. The CLI reads it from the environment. HTTP and MCP use Bearer authentication. Binding to a non-loopback address requires authentication.

If the host or port changes, set `FLOWLLM_URL` in terminal B to the service root without a trailing slash. In a separate MCP client, use the new address with `/mcp` appended. See [startup options and authentication](../guide/deployment.md).

In **terminal B**, set `FLOWLLM_TOKEN` if authentication is enabled, then check readiness with `flowdemo health_check`. Look for `answer.ready=true`. The four examples call `greet`. Skip startup and the health check for the embedded SDK.

| Job type | Remote CLI | HTTP | MCP | Embedded SDK |
| --- | --- | --- | --- | --- |
| `json` | Command | JSON | Tool call | `app.call()` |
| `stream` | Line by line | SSE | Unavailable | `app.stream()` |
| `manage_service` | Administrator | Administrator | Administrator | Unavailable in a regular embedded app |

Remote calls require [publication and caller access](configuration.md).

## CLI

```sh
# Optional. Override the service root if the host or port changed.
# export FLOWLLM_URL="http://127.0.0.1:8080"
# Required only for authenticated services. Use a valid token for this server.
# export FLOWLLM_TOKEN="<your-private-token>"

flowdemo help name=greet
flowdemo languages
flowdemo greet name=Flow
```

The CLI parses each `key=value` value as JSON and keeps it as a string if parsing fails. Use dots for nested fields. Shell-quote lists, objects, and arguments containing spaces, as in `'sections=["cpu","memory"]'`. To pass digits as a string, use `'name="123"'`.

| Command | Where it runs |
| --- | --- |
| `flowdemo start` | Start a local managed service |
| `flowdemo run greet name=Flow` | Run one local job in a fresh instance |
| `flowdemo build_skill --output SKILL.md` | The service returns Markdown and the client writes the file |
| `flowdemo plugins list`, `flowdemo plugins inspect NAME` | Read plugins in the current Python environment |
| `flowdemo daemon status`, `restart`, `stop` | Contact the daemon through the local workspace. Restart requires `request_key` |
| `flowdemo greet name=Flow` | Send the job name and arguments to the HTTP service |

`--config FILE` selects the deployment. Remote clients read the service address and token variable. `run JOB` creates an embedded application and accepts only enabled, exposed jobs. All `key=value` arguments after the job name belong to the job.

Regular calls return JSON. The CLI exits with code 1 on `success=false` or an HTTP error. Streaming calls print the content after each `data: ` prefix.

Local and remote jobs share `--output FILE`. For example, `flowdemo greet name=Flow --output greeting.txt` saves the greeting and `flowdemo run languages --output languages.json` saves a JSON array. The CLI writes strings verbatim, other answers as JSON and streams line by line as displayed. For regular calls, the printed JSON contains the file path in `answer`. Only a successful write replaces the target file. An argument such as `output=value` still goes to the job.

If you set `FLOWLLM_URL`, the remote CLI contacts that service without requiring a local profile. Choose a profile when starting the service. The local daemon commands use `workspace.root`, `workspace.instance` and the optional `workspace.state_root`.

## HTTP

<!-- example http -->

```sh
# Default local service
curl --json '{"name":"Flow"}' "${FLOWLLM_URL:-http://127.0.0.1:8080}/jobs/greet"

# For authenticated services, use this command instead
# curl -H "Authorization: Bearer $FLOWLLM_TOKEN" --json '{"name":"Flow"}' "${FLOWLLM_URL:-http://127.0.0.1:8080}/jobs/greet"
```

Send `POST /jobs/<job_name>` with a JSON object. An empty body is equivalent to `{}`. With authentication enabled, add `Authorization: Bearer <token>`. A Python `Request` model trims strings and rejects unknown fields by default. `greet` uses [GreetRequest](../../../flowdemo/flowdemo/greetings.py). Jobs that declare YAML `parameters` use JSON Schema. They preserve whitespace and reject extra fields unless the schema allows them.

### Response fields

| Field | Meaning |
| --- | --- |
| `success` | Whether this job succeeded |
| `answer` | Business result, such as `"Hello, Flow!"`. On failure this is `null` |
| `metadata` | Once execution starts, includes `job`, `request_id`, `execution_id`, `worker_id`, `phase`, and `duration_ms` |
| `metadata.error` | On failure, provides `code`, `message`, and `retryable` |

A successful ordinary request returns HTTP 200. An accepted service restart returns 202. Check readiness separately for the new worker.

<details>
<summary>Full response for <code>greet</code></summary>

<!-- example response -->

```json
{
  "success": true,
  "answer": "Hello, Flow!",
  "metadata": {
    "job": "greet",
    "worker_id": "ab4cda5df9764129acfa1d0b12f70cfa",
    "execution_id": "9433cacb913c42cb9ba688af8626992b",
    "request_id": "45135da637db4e18bbcc243619f69d95",
    "phase": "call",
    "duration_ms": 0.059
  }
}
```

</details>

### SSE

POST to a published `stream` job to receive `text/event-stream`. [Word stream example](../concepts/jobs.md)

```text
data: {"event":"data","data":"Hello"}

data: {"event":"data","data":"Flow"}

data: [DONE]
```

During idle periods, the server may send `: ping`. Once streaming starts, errors arrive in chunks with `event="error"`. The end marker only signals that the stream ended. The corresponding SDK event is `done`.

## MCP

In an MCP client, select Streamable HTTP and enter `http://127.0.0.1:8080/mcp`. Call `greet` with `{"name":"Flow"}`. Set a Bearer token if authentication is enabled. This Python example reads the optional URL and token from the environment.

<!-- example mcp -->

```python
import asyncio
import os
from fastmcp import Client

async def main():
    url = os.getenv("FLOWLLM_URL") or "http://127.0.0.1:8080"
    token = os.getenv("FLOWLLM_TOKEN") or None
    async with Client(url.rstrip("/") + "/mcp", auth=token) as client:
        print([tool.name for tool in await client.list_tools()])
        result = await client.call_tool("greet", {"name": "Flow"})
        print(result.structured_content["answer"])

asyncio.run(main())
```

The tool name is `service.mcp.prefix` followed directly by the original job name. The default prefix is empty. If a client adds aliases, use the name returned by discovery. On failure, check the client exception or error flag.

## Python SDK

The SDK creates the app in the current Python process. It needs no server, port or token.

<!-- example sdk -->

```python
import asyncio
from flowdemo import FlowDemo

async def main():
    async with FlowDemo() as app:
        result = await app.call("greet", name="Flow")
        print(result.answer if result.success else result.metadata["error"])

asyncio.run(main())
```

`app.call()` returns a `Response`. Convert it to a dictionary with `result.model_dump(mode="json")`. For streaming, iterate over `app.stream()`. For remote Python clients, see [Embed FlowLLM](../developers/embedding.md).

## Common errors

When `manage_jobs` cancels an execution, a regular call returns `metadata.error.code="cancelled"`. A stream sends an error event before `[DONE]`. Future scheduled runs continue.

| HTTP status | `metadata.error.code` | What to do |
| --- | --- | --- |
| 400 | `unsupported_action` and other errors without a specific mapping | Check the action and target type |
| 401 / 403 | `unauthenticated` / `forbidden` | Check credentials or permission for this operation |
| 404 | `not_found` | Check the tool, target, and current caller’s visibility |
| 409 | `request_conflict`, `stale_worker` | Verify the request key and current worker |
| 413 | `too_large` | Reduce the data sent through the daemon channel or the size of one result |
| 422 | `invalid_request` | Read the error details and check arguments with `help name=...` |
| 429 | `queue_full` | Inspect the task queue and wait for capacity |
| 500 | `internal_error` | Find the execution ID in the logs |
| 503 | `not_started`, `daemon_unavailable`, `draining` | Check the daemon and worker readiness |
| 504 | `outcome_unknown` | Check the operation’s outcome before retrying |

## Web on the service port

Set `AppSpec(web_assets="flowdemo:static", ...)` in Python. The package must include `index.html` and its assets. To try FlowDemo on loopback, use `flowdemo start service.web.enabled=true service.web.auth.type=anonymous` and open `http://127.0.0.1:8080/`. The page posts to `/api/greet` as the viewer. `/jobs/greet` uses service authentication. Both paths return the same envelope. Browser metadata is restricted. See [configuration](configuration.md). [Try the web page](../start/web.md).

[HTTP implementation](../../../flowllm/services/http/server.py) · [Built-in jobs](builtin-jobs.md) · [Documentation](../index.md)
