# Quickstart

[中文](../../zh/getting-started/01-quickstart.md)

Use the included FlowDemo application for this walkthrough. Use Python 3.11 or newer on Linux or macOS. Activate the same Python environment in both terminals.

**1. Install from source**

<!-- example setup -->

```sh
git clone https://github.com/FlowLLM-AI/flowllm.git
cd flowllm
pip install -e . -e ./flowdemo
```

**2. Start the service in terminal A and leave it running**

<!-- example start -->

```sh
# HTTP  http://127.0.0.1:8080
# MCP   http://127.0.0.1:8080/mcp
# Optional on loopback. Uncomment and replace the token to enable authentication.
# export FLOWLLM_TOKEN="<your-private-token>"

# Host and port are optional. For these defaults, run flowdemo start.
flowdemo start service.host=127.0.0.1 service.port=8080
```

`flowdemo start` serves `greet` and `languages`. Use `flowllm start` to serve the framework alone and `flowllm version` to check it.

**The local service needs no token by default.** Once the server has `FLOWLLM_TOKEN` or role credentials, all remote calls require a token, including health checks. The CLI reads its environment. HTTP and MCP use `Authorization: Bearer <token>`. Non-loopback listeners require authentication.

To switch ports, run `flowdemo daemon stop` in the launch directory, then start with `flowdemo start service.host=127.0.0.1 service.port=8090 workspace_dir=.flowdemo`. Run `export FLOWLLM_URL=http://127.0.0.1:8090` in terminal B. The CLI, HTTP and MCP examples below all use this address.

**3. Check readiness and make a call in terminal B**

<!-- example run -->

```sh
# Optional. Override the service root if the host or port changed.
# export FLOWLLM_URL="http://127.0.0.1:8080"
# Required only for authenticated services. Use a valid token for this server.
# export FLOWLLM_TOKEN="<your-private-token>"

flowdemo health_check
flowdemo greet name=Flow
```

Check that `answer.ready` is `true`. The second command calls `greet` and returns `Hello, Flow!` in `answer`.

Successful response, abbreviated · [Response fields](../reference/01-api.md#response-fields)

```json
{
  "success": true,
  "answer": "Hello, Flow!",
  "metadata": { "job": "greet" }
}
```

## Four ways to call the app

Try the same greeting in Chinese. Each example returns **你好，Flow！**

CLI, HTTP and MCP use the service in terminal A. Use `flowdemo languages` to list supported languages.

### CLI

```sh
flowdemo greet name=Flow language=zh
```

### HTTP

If authentication is enabled, add `-H "Authorization: Bearer $FLOWLLM_TOKEN"` to `curl`.

```sh
curl --json '{"name":"Flow","language":"zh"}' \
  "${FLOWLLM_URL:-http://127.0.0.1:8080}/greet"
```

### MCP

Call `greet` over Streamable HTTP. In an existing MCP client, pass `{"name":"Flow","language":"zh"}` as the tool arguments.

```python
import asyncio
import os
from fastmcp import Client

async def main():
    url = os.getenv("FLOWLLM_URL") or "http://127.0.0.1:8080"
    token = os.getenv("FLOWLLM_TOKEN") or None
    async with Client(url.rstrip("/") + "/mcp", auth=token) as client:
        result = await client.call_tool("greet", {"name": "Flow", "language": "zh"})
        print(result.structured_content["answer"])

asyncio.run(main())
```

### Python SDK

Call the app in process without a server or token.

```python
import asyncio
from flowdemo import FlowDemo

async def main():
    async with FlowDemo() as app:
        result = await app.call("greet", name="Flow", language="zh")
        print(result.answer)

asyncio.run(main())
```

[API details and more examples](../reference/01-api.md) · [Startup options and authentication](../operations/01-deployment.md)

## Generate an agent skill

With the service running, use terminal B to save a guide. Copy the `skills/flowdemo/` folder to your agent’s skills directory and give it CLI or MCP access.

```sh
flowdemo build_skill language=en --output skills/flowdemo/SKILL.md
```

> Use FlowDemo to list supported languages, then greet Flow in Chinese.

The guide lists CLI commands and MCP tools visible to the caller. The agent can call `languages` and then `greet` to get `你好，Flow！`. [Connect an agent](04-agent.md)

## Check status and stop

Run these from the service launch directory. Repeat `workspace_dir=…` if you changed the workspace.

```sh
flowdemo daemon status
flowdemo daemon stop
```

For a one-off local run, use `flowdemo start job=greet name=Flow`. The `start job=…` form runs in the current process and exits without contacting the service.

[Build your first app](02-first-app.md) · [Generate a skill](03-skill.md) · [Documentation](../index.md)
