# Embed FlowLLM in an existing application

[中文](../../zh/guides/04-embedding.md)

If your Python service already manages its processes and logs, create the application directly. In-process calls require no network connection. The daemon and scheduler stay off by default.

## Call a job directly

Install the [example application](../getting-started/01-quickstart.md) and run this code.

```python
import asyncio
import logging
from flowapp import FlowApp


async def main():
    async with FlowApp(logger=logging.getLogger("host")) as app:
        result = await app.call("demo", name="Flow")
        print(result.answer if result.success else result.metadata["error"])


asyncio.run(main())
```

The output is `Hello, Flow!`. A long-running host can call `await app.start()` on startup, reuse the instance across requests, and call `await app.close()` on shutdown. Use [app.stream()](02-jobs.md) for streaming jobs.

## Reuse resources opened by the host

`borrowed` matches components by type and instance name. The host below lends its memory monitoring component to the built-in `machine_status` tool. The component stays available after the application closes.

```python
import asyncio
from flowllm import Application
from flowllm.components import LocalMachineComponent
from flowllm.core import Caller


async def main():
    machine = LocalMachineComponent()
    await machine.start()
    try:
        async with Application(
            presets=["operations"],
            borrowed={"machine": {"default": machine}},
            scope=Caller("host", {"machine_status": {"sections": ["memory"]}}),
        ) as app:
            result = await app.call("machine_status", sections=["memory"])
            print(result.answer["sections"]["memory"])
            assert not (await app.call("version")).success
        assert machine.is_started
    finally:
        await machine.close()


asyncio.run(main())
```

Borrowed instances must already be running and match the type declared by the step. Nested calls inherit the original caller’s identity. The host’s `scope` can only narrow permissions. Keep `scheduler=False` for a single query. For periodic work, set `scheduler=True` on a designated instance to avoid duplicate runs across replicas.

## Call a tool in another process

Use the clients in `flowllm.components`. Start the service with `flowapp start` before running this example.

```python
import asyncio
from flowllm.components import HttpClient, MCPClient


async def main():
    root = "http://127.0.0.1:8080"
    for client in (HttpClient(url=root), MCPClient(url=root + "/mcp")):
        await client.start()
        try:
            print(await client.list_actions())
            print(await client.call("demo", name="Flow"))
        finally:
            await client.close()


asyncio.run(main())
```

`HttpClient.call()` returns a `Response` for ordinary JSON calls. `MCPClient.call()` takes the tool name listed by the connection and returns structured content on success. Both clients read credentials from `FLOWLLM_TOKEN` by default. If you started FlowApp for this example, stop it with `flowapp daemon stop`.

[Develop plugins](05-plugins.md) · [Application source](../../../flowllm/core/application.py) · [Documentation](../index.md)
