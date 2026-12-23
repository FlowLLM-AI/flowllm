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
from flowllm.components.machine import LocalMachineComponent
from flowllm import Caller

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

A restricted host must include each automatic job in `scope`. By default, setup checks all component dependencies. With `lazy_components=True` a job loads its dependencies on first use. With lazy loading, `manage_components` lists configured instances and starts only the selected component and its dependencies for `health` or `stats`. Pass the target name positionally to `call` or `stream` so that `job_name` stays available as input, as in `await app.call("lookup", job_name="report")`.

## Connect to a running application

Use an HTTP or MCP client to call a running service from Python. Run `flowdemo start` in terminal A and the script in terminal B. The default local service needs no token. For authenticated access set `FLOWLLM_TOKEN` in terminal B.

```python
import asyncio
import os
from flowllm.components.client import ClientSettings, HttpClient, MCPClient

async def main():
    root = (os.getenv("FLOWLLM_URL") or "http://127.0.0.1:8080").rstrip("/")
    for client in (HttpClient(settings=ClientSettings(url=root)), MCPClient(settings=ClientSettings(url=root + "/mcp"))):
        await client.start()
        try:
            print(await client.list_actions())
            print(await client.call("greet", name="Flow"))
        finally:
            await client.close()

asyncio.run(main())
```

| Client | `list_actions()` | `call()` |
| --- | --- | --- |
| `HttpClient` | `list[dict]` with names, descriptions and parameters. A failed `help` raises `FlowError`. | Use the job name. Check `Response.success` and `metadata["error"]` for a job failure. |
| `MCPClient` | `list[str]` with published tool names, including any prefix | Use the listed name. Returns structured content (`dict` or `None`). Tool errors raise exceptions. |

Both clients read `FLOWLLM_TOKEN` by default. Connection failures raise exceptions. If you started FlowDemo for this example, stop it with `flowdemo daemon stop`.

[Develop plugins](05-plugins.md) · [Application source](../../../flowllm/core/application.py) · [Documentation](../index.md)
