# Embed FlowLLM in an existing application

[中文](../../zh/guides/04-embedding.md)

Import [FlowDemo](../../../flowdemo/flowdemo/__init__.py) to run the same application inside a Python service or agent. The host controls startup and shutdown. The daemon and scheduler stay off by default.

## Call a job directly

[Install FlowDemo](../getting-started/01-quickstart.md).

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

The output is `Hello, Flow!`. A long-running host can call `await app.start()` on startup, reuse the instance across requests, and call `await app.close()` on shutdown. Use [app.stream()](02-jobs.md) for streaming jobs.

## Reuse resources opened by the host

`borrowed` matches components by type and instance name. The host owns the component’s lifecycle.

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

## Connect to a running application

Start the service with `flowdemo start`.

```python
import asyncio
from flowllm.components import HttpClient, MCPClient

async def main():
    root = "http://127.0.0.1:8080"
    for client in (HttpClient(url=root), MCPClient(url=root + "/mcp")):
        await client.start()
        try:
            print(await client.list_actions())
            print(await client.call("greet", name="Flow"))
        finally:
            await client.close()

asyncio.run(main())
```

`HttpClient.call()` returns a `Response` for ordinary JSON calls. `MCPClient.call()` takes the tool name listed by the connection and returns structured content on success. Both clients read credentials from `FLOWLLM_TOKEN` by default. If you started FlowDemo for this example, stop it with `flowdemo daemon stop`.

[Develop plugins](05-plugins.md) · [Application source](../../../flowllm/core/application.py) · [Documentation](../index.md)
