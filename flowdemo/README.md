# FlowDemo

[简体中文](README_ZH.md)

FlowDemo is a bilingual greeting app built with FlowLLM. The `languages` and `greet` jobs share a [Greeter](flowdemo/greetings.py) and a single [application configuration](flowdemo/default.yaml).

## Install and start

Run these commands from the FlowLLM repository root and leave terminal A open.

```sh
pip install -e . -e ./flowdemo
```

```sh
# HTTP  http://127.0.0.1:8080
# MCP   http://127.0.0.1:8080/mcp
# Optional on loopback. Uncomment and replace the token to enable authentication.
# export FLOWLLM_TOKEN="<your-private-token>"

# Host and port are optional. For these defaults, run flowdemo start.
flowdemo start service.host=127.0.0.1 service.port=8080
```

**The local service needs no token by default.** Once the server has `FLOWLLM_TOKEN` or role credentials, all remote calls require a token, including health checks. The CLI reads its environment. HTTP and MCP use `Authorization: Bearer <token>`. Non-loopback listeners require authentication.

To run alongside another app, use `flowdemo start service.host=127.0.0.1 service.port=8090` for this example. Run `export FLOWLLM_URL=http://127.0.0.1:8090` in terminal B.

Use the same Python environment in terminal B.

```sh
# Optional. Override the service root if the host or port changed.
# export FLOWLLM_URL="http://127.0.0.1:8080"
# Required only for authenticated services. Use a valid token for this server.
# export FLOWLLM_TOKEN="<your-private-token>"

flowdemo health_check
flowdemo languages
flowdemo greet name=Flow
```

Check for `answer.ready=true`. The last two commands return `["en", "zh"]` and `Hello, Flow!` in `answer`.

## Four ways to call the app

Try the same greeting in Chinese. Each example returns **你好，Flow！**

CLI, HTTP and MCP use the service in terminal A.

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

## Generate an agent skill

```sh
flowdemo build_skill language=en --output skills/flowdemo/SKILL.md
```

Copy `skills/flowdemo/` to the agent’s skills directory. Configure CLI or MCP access and ask the agent to list languages and greet Flow in Chinese. When finished, run `flowdemo daemon stop` in the launch directory.

[Startup and authentication](../docs/en/operations/01-deployment.md) · [Build your first app](../docs/en/getting-started/02-first-app.md) · [CLI, MCP, HTTP and Python SDK](../docs/en/reference/01-api.md)
