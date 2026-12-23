# FlowDemo

[简体中文](README_ZH.md)

FlowDemo is a bilingual greeting app built with FlowLLM. The `languages` and `greet` jobs share a [Greeter](flowdemo/greetings.py) and a single [application configuration](flowdemo/default.yaml).

## Quickstart

Open two terminals on Linux or macOS and use the same Python 3.11+ environment in both.

**1. Install from the FlowLLM repository root**

```sh
pip install -e . -e ./flowdemo
```

**2. Start FlowDemo in terminal A and leave it running**

```sh
flowdemo start
```

**3. Call `greet` in terminal B**

```sh
flowdemo greet name=Flow
```

The `answer` field contains `Hello, Flow!`. [More ways to install, start and call FlowDemo](../docs/en/start/quickstart.md)

## Four ways to call the app

In terminal B, run `flowdemo languages` to see `["en", "zh"]`. Try a different language below or [open the greeting form](../docs/en/start/web.md).

With `language` set to `en`, the CLI and HTTP examples return `Hello, Flow!` in the JSON `answer` field. The MCP and Python SDK examples print the greeting directly.

CLI, HTTP and MCP use the service in terminal A.

### CLI

```sh
flowdemo greet name=Flow language=en
```

### HTTP

If authentication is enabled, add `-H "Authorization: Bearer $FLOWLLM_TOKEN"` to `curl`.

```sh
curl --json '{"name":"Flow","language":"en"}' \
  "${FLOWLLM_URL:-http://127.0.0.1:8080}/jobs/greet"
```

### MCP

Call `greet` over Streamable HTTP. In an existing MCP client, pass `{"name":"Flow","language":"en"}` as the tool arguments.

```python
import asyncio
import os
from fastmcp import Client

async def main():
    url = os.getenv("FLOWLLM_URL") or "http://127.0.0.1:8080"
    token = os.getenv("FLOWLLM_TOKEN") or None
    async with Client(url.rstrip("/") + "/mcp", auth=token) as client:
        result = await client.call_tool("greet", {"name": "Flow", "language": "en"})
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
        result = await app.call("greet", name="Flow", language="en")
        print(result.answer)

asyncio.run(main())
```

## Generate an agent skill

```sh
flowdemo build_skill language=en --output skills/flowdemo/SKILL.md
```

Copy `skills/flowdemo/` to the agent’s skills directory. Configure CLI or MCP access and ask the agent to list languages and greet Flow in English. When finished, run `flowdemo daemon stop` in the launch directory.

[Startup and authentication](../docs/en/guide/deployment.md) · [Build your first app](../docs/en/developers/first-app.md) · [CLI, MCP, HTTP and Python SDK](../docs/en/reference/interfaces.md)
