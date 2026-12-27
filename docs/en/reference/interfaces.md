# Interfaces

[中文](../../zh/reference/interfaces.md)

Follow the [quickstart](../start/quickstart.md#install-from-source-and-try-flowdemo) to run `flowdemo start` in terminal A. Use terminal B for the CLI, HTTP and MCP examples below. The default service URL is `http://127.0.0.1:8080`. The SDK runs directly in a Python process.

See [deployment](../guide/deployment.md) to change the address or enable authentication. HTTP and MCP use a bearer token. The CLI reads `FLOWDEMO_TOKEN` from the environment.

| Result | Remote CLI | HTTP | MCP | Embedded SDK |
| --- | --- | --- | --- | --- |
| Final answer | Command | JSON | Tool call | `app.call()` |
| Progress and final answer | `--stream` | SSE | Final result only | `app.stream()` |

[Published jobs](configuration.md) are shared by CLI, HTTP and MCP. One job supports both response modes.

## CLI

```sh
flowdemo help name=greet
flowdemo languages
flowdemo greet name=Flow
```

The CLI parses each `key=value` value as JSON and keeps it as a string if parsing fails. Use dots for nested fields. Shell-quote lists, objects, and arguments containing spaces, as in `'sections=["cpu","memory"]'`. To pass digits as a string, use `'name="123"'`.

| Command | Where it runs |
| --- | --- |
| `flowdemo start` | Start a local managed service |
| `flowdemo run greet name=Flow` | Run one local job in a fresh instance |
| `flowdemo greet name=Flow --output greeting.txt` | Save the answer on the client |
| `flowdemo plugin list`, `flowdemo plugin list name=news` | Inspect local entry points and manifests |
| `flowdemo daemon status`, `restart`, `stop` | Contact the daemon through the local workspace |
| `flowdemo greet name=Flow` | Send the job name and arguments to the HTTP service |

Set `config=app.yaml` before a local job, as in `flowdemo run config=app.yaml greet name=Flow`. Arguments after the job name belong to the job. Both local and remote CLI require `enabled` and `expose`.

The CLI prints the answer by default. Add `--json` for the full response. Failures return a nonzero exit code. With `--stream` progress goes to standard error and the final answer to standard output.

For `--output FILE`, strings are written verbatim and other final answers as JSON. Failed calls leave the destination intact. A parameter like `output=value` still goes to the job.

The remote CLI uses `--url`, then `FLOWDEMO_URL`, local service discovery and finally the default address. It reports failure at the selected address without switching servers.

## HTTP

<!-- example http -->

```sh
# Default local service
curl --json '{"name":"Flow"}' "${FLOWDEMO_URL:-http://127.0.0.1:8080}/jobs/greet"

# For authenticated services, use this command instead
# curl -H "Authorization: Bearer $FLOWDEMO_TOKEN" --json '{"name":"Flow"}' "${FLOWDEMO_URL:-http://127.0.0.1:8080}/jobs/greet"
```

Send `POST /jobs/<job_name>` with a JSON object and include `Authorization: Bearer <token>` if required. Models extending `Request` reject unknown fields. [GreetRequest](../../../examples/flowdemo/core/steps/greetings.py) supplies defaults and restrictions for the same fields across all clients.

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

Send `Accept: text/event-stream` with the same POST body. Steps can emit progress. A simple greeting emits only the final event. [Streaming example](../concepts/jobs.md)

```text
data: {"event":"data","data":"Hello"}

data: {"event":"done","data":{"success":true,"answer":"Hello, Flow!","metadata":{}}}
```

The example omits execution metadata. The final `done` carries a complete response, including errors. A connection may receive `: ping` while waiting. An interrupted stream without `done` has no confirmed outcome.

## MCP

In an MCP client, select Streamable HTTP and enter `http://127.0.0.1:8080/mcp`. Call `greet` with `{"name":"Flow"}`. Set a Bearer token if authentication is enabled. This Python example reads the optional URL and token from the environment.

<!-- example mcp -->

```python
import asyncio
import os
from fastmcp import Client

async def main():
    url = os.getenv("FLOWDEMO_URL") or "http://127.0.0.1:8080"
    token = os.getenv("FLOWDEMO_TOKEN") or None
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

`app.call()` returns a `Response`. Convert it to a dictionary with `result.model_dump(mode="json")`. For streaming, iterate over `app.stream()`. For remote Python clients, see [Embed an app](../developers/embedding.md).

## Common errors

A cancelled job reports `metadata.error.code=cancelled`. A cancellation leaves future scheduled runs enabled.

| HTTP status | `metadata.error.code` | What to do |
| --- | --- | --- |
| 400 | `unsupported_action` and other errors without a specific mapping | Check the action and target type |
| 401 / 403 | `unauthenticated` / `forbidden` | Check credentials or permission for this operation |
| 404 | `not_found` | Check the tool, target, and current caller’s visibility |
| 409 | `stale_worker` | Check the current worker ID before trying again |
| 413 | `too_large` | Reduce the data sent through the daemon channel or the size of one result |
| 422 | `invalid_request` | Read the error details and check arguments with `help name=...` |
| 500 | `internal_error` | Find the execution ID in the logs |
| 503 | `not_started`, `daemon_unavailable`, `draining` | Check the daemon and worker readiness |
| 504 | `outcome_unknown` | Check the operation’s outcome before retrying |

## Web on the service port

Set `web_assets = "flowdemo:static"` in Python. The package must include `index.html` and its assets. If the earlier service is still running, stop it with `flowdemo daemon stop`. Set `FLOWDEMO_TOKEN`, run `flowdemo start service.web.enabled=true` and open `http://127.0.0.1:8080/`. Sign in as `studio` with the service token. The browser and CLI both use `/jobs/greet` and the same service token. Browser responses include less metadata. See [configuration](configuration.md) and the [web walkthrough](../start/web.md).

[HTTP implementation](https://github.com/agentscope-ai/ReMe/blob/ad7c0ddab389fd13e61849c92f5099cfaf4e6bb3/reme/app/services/http/server.py) · [Built-in jobs](builtin-jobs.md) · [Documentation](../index.md)
