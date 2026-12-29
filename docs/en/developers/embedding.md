# Embed a FlowLLM application

[中文](../../zh/developers/embedding.md)

Import [FlowDemo](../../../examples/flowdemo/core/application.py) to run the same application inside a Python service or agent. The host controls startup and shutdown. The daemon and scheduler stay off by default.

## Call a job directly

[Install FlowDemo](../start/quickstart.md#install-from-source-and-try-flowdemo).

```python
import asyncio
import logging
from flowdemo import FlowDemo

async def main():
    async with FlowDemo(logger=logging.getLogger("host")) as app:
        result = await app.call("greet", name="Flow")
        print(result.answer if result.success else result.metadata["error"])

asyncio.run(main())
```

The output is `Hello, Flow!`. A long-running host can call `await app.start()` on startup, reuse the instance across requests, and call `await app.close()` on shutdown. Use [app.stream()](../concepts/jobs.md) for streaming jobs.

## Reuse a component inside the application

An application can reuse one component across calls. This example reads host memory using the Machine plugin included in `FlowLLMApp`.

```python
import asyncio
from flowllm import FlowLLMApp


async def main():
    async with FlowLLMApp() as app:
        machine = await app.component("machine")
        result = await app.call("machine_status", sections=["memory"])
        print(result.answer["sections"]["memory"])
        assert machine is await app.component("machine")


asyncio.run(main())
```

The application closes its components when the block exits. For a standalone probe, import `LocalMachine` with `from flowllm.plugins.machine.components.machine import LocalMachine` and use `async with LocalMachine() as machine`. Only one instance should run schedules for a shared archive.

Pass the job name positionally to `call` or `stream` so that `job_name` remains available as a request field. Local code can call private jobs. Calls made from an authenticated route inherit the caller’s access within that application. Use a service client to call another application.

## Connect to a running application

Use an HTTP or MCP client to call a running service from Python. Run `flowdemo start` in terminal A and the script in terminal B. The default local service needs no token. For authenticated access set `FLOWDEMO_TOKEN` in terminal B.

```python
import asyncio
import os

from flowllm.core import (
    HttpServiceClient,
    MCPServiceClient,
    ServiceClientSettings,
)


async def main():
    root = (os.getenv("FLOWDEMO_URL") or "http://127.0.0.1:8080").rstrip("/")
    settings = ServiceClientSettings(url=root, token_env="FLOWDEMO_TOKEN")
    async with HttpServiceClient(settings=settings) as http:
        print(await http.list_actions())
        async for chunk in http.stream("greet", name="Flow"):
            if chunk.event == "done":
                result = chunk.data
                print(result.answer if result.success else result.metadata["error"])
            else:
                print(chunk.data)

    settings = ServiceClientSettings(url=root + "/mcp", token_env="FLOWDEMO_TOKEN")
    async with MCPServiceClient(settings=settings) as mcp:
        print(await mcp.list_actions())
        reply = await mcp.call("greet", name="Flow")
        print(reply.structured_content, reply.content)


asyncio.run(main())
```

| Client | `list_actions()` | `call()` |
| --- | --- | --- |
| `HttpServiceClient` | `list[dict]` of job summaries. A failed `help` raises `FlowError`. | Use the job name. Check `Response.success` and `metadata["error"]` for a job failure. |
| `MCPServiceClient` | `list[str]` with published tool names, including any prefix | Use the listed name. Returns a `CallToolResult` with `content` (such as text or images) and optional `structured_content`. Tool errors raise exceptions. |

HTTP `stream()` yields a `JobChunk` for each `ctx.emit()` and ends with a `done` chunk carrying a `Response`. The example only sends `done`. If the event stream ends without it, the client raises `FlowError("incomplete_stream")`.

Both clients explicitly select the remote service’s token variable. By default, they send no token. Connection failures raise exceptions. Stop the service with `flowdemo daemon stop`.

For a [Step](../concepts/steps.md) that calls another service, declare `Ref(BaseServiceClient)` and configure a `service_client` component. Choose `backend: http` or `backend: mcp` to match the built-in registrations `@register("http")` and `@register("mcp")`.

The worker uses `daemon_client` for its private connection to the daemon. It passes a running client to `FlowLLMApp(daemon_client=...)` and closes it when the worker exits. This connection needs no separate port or token configuration.

[Application source](../../../flowllm/core/application.py)
