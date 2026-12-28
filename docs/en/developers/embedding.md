# Embed a reme.app application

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

## Reuse resources opened by the host

Use `pip install flowllm` or the reference app from the same source checkout. `borrowed` matches components by type and instance name. The host manages their lifecycle.

```python
import asyncio
from flowllm import FlowLLM
from flowllm.plugins.machine.components.local import Machine

async def main():
    machine = Machine()
    await machine.start()
    try:
        async with FlowLLM(
            borrowed={"machine": {"default": machine}},
        ) as app:
            result = await app.call("machine_status", sections=["memory"])
            print(result.answer["sections"]["memory"])
            assert (await app.call("version")).success
        assert machine.is_started
    finally:
        await machine.close()

asyncio.run(main())
```

Borrowed instances must be started by the host and match the declared type. The host closes them. A borrowed Machine checks the disk containing its own workspace. For a standalone `Machine()`, this defaults to the host’s working directory. Keep `scheduler=False` for a single query. Only one instance should run schedules for a shared archive.

Pass the job name positionally to `call` or `stream` so that `job_name` remains available as a request field. Treat in-process calls as trusted. A public service applies its own exposure and authentication checks.

## Connect to a running application

Use an HTTP or MCP client to call a running service from Python. Run `flowdemo start` in terminal A and the script in terminal B. The default local service needs no token. For authenticated access set `FLOWDEMO_TOKEN` in terminal B.

```python
import asyncio
import os

from reme.app.components.service_client import (
    HttpServiceClient,
    MCPServiceClient,
    ServiceClientSettings,
)


async def main():
    root = (os.getenv("FLOWDEMO_URL") or "http://127.0.0.1:8080").rstrip("/")
    clients = (
        HttpServiceClient(settings=ServiceClientSettings(url=root, token_env="FLOWDEMO_TOKEN")),
        MCPServiceClient(settings=ServiceClientSettings(url=root + "/mcp", token_env="FLOWDEMO_TOKEN")),
    )
    for client in clients:
        async with client:
            print(await client.list_actions())
            print(await client.call("greet", name="Flow"))


asyncio.run(main())
```

| Client | `list_actions()` | `call()` |
| --- | --- | --- |
| `HttpServiceClient` | `list[dict]` of job summaries. A failed `help` raises `FlowError`. | Use the job name. Check `Response.success` and `metadata["error"]` for a job failure. |
| `MCPServiceClient` | `list[str]` with published tool names, including any prefix | Use the listed name. Returns structured content (`dict` or `None`). Tool errors raise exceptions. |

Both clients explicitly select the remote service’s token variable. By default, they send no token. Connection failures raise exceptions. Stop the service with `flowdemo daemon stop`.

For a [Step](../concepts/steps.md) that calls another service, declare `Ref(BaseServiceClient)` and configure a `service_client` component. Choose `backend: http` or `backend: mcp` to match the built-in registrations `@register("http")` and `@register("mcp")`.

The worker uses `daemon_client` for its private connection to the daemon. It supplies a running `LocalDaemonClient` to management steps through `Ref(BaseDaemonClient)`. This connection needs no separate port or token configuration.

[Develop plugins](plugins.md) · [Application source](https://github.com/agentscope-ai/ReMe/blob/2aaccbc5da113cd813ae5f73f0cf898691d8f4a3/reme/app/core/application.py) · [Documentation](../index.md)
