# 嵌入 FlowLLM 应用

[English](../../en/developers/embedding.md)

在 Python 服务或 Agent 中导入 [FlowDemo](../../../examples/flowdemo/core/application.py)，就能在当前进程里运行同一个应用。宿主控制启动和关闭，默认不启动 Daemon 和调度器。

## 直接调用

[安装 FlowDemo](../start/quickstart.md#从源码安装并体验-flowdemo)。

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

输出为 `Hello, Flow!`。长期运行的宿主可在启动时 `await app.start()`，为多次请求复用同一个实例，在退出时 `await app.close()`。流式 Job 使用 [app.stream()](../concepts/jobs.md)。

## 在应用内复用组件

在同一个应用中，多次调用可以共用一个组件。下面的例子用 `FlowLLMApp` 自带的 Machine 读取主机内存信息。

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

退出 `async with` 后，应用会关闭自己创建的组件。要单独使用 Machine，先用 `from flowllm.plugins.machine.components.machine import LocalMachine` 导入组件，再用 `async with LocalMachine() as machine` 管理它的生命周期。共享存储时只让一个实例运行定时任务。

调用 `call` 或 `stream` 时将任务名作为位置参数，保留 `job_name` 用作业务字段。本地代码可调用私有 Job。已认证路由内的调用继承当前应用中调用方的权限。要调用另一个应用，请使用服务客户端。

## 连接已运行的应用

要从 Python 访问已有服务，请使用下面的 HTTP 或 MCP 客户端。在终端 A 执行 `flowdemo start`，在终端 B 运行脚本。本机默认无需令牌。服务开启鉴权时，在终端 B 设置 `FLOWDEMO_TOKEN`。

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

| 客户端 | `list_actions()` | `call()` |
| --- | --- | --- |
| `HttpServiceClient` | `list[dict]`，列出 Job 摘要。`help` 失败时抛出 `FlowError` | 用 Job 原名调用，检查 `Response.success`，失败时读取 `metadata["error"]` |
| `MCPServiceClient` | `list[str]`，含工具前缀 | 用列表中的工具名调用，返回 `CallToolResult`，`content` 保留文本、图像等内容，`structured_content` 可能为空，工具报错时抛出异常 |

HTTP `stream()` 为每次 `ctx.emit()` 返回一个 `JobChunk`，最后的 `done` 事件携带 `Response`。本例只返回 `done`。如果事件流结束时仍未收到 `done`，客户端会抛出 `FlowError("incomplete_stream")`。

两个客户端显式指定远端服务的令牌变量，默认不发送令牌。连接失败会抛出异常。用 `flowdemo daemon stop` 关闭服务。

[Step](../concepts/steps.md) 调用其他服务时，声明 `Ref(BaseServiceClient)`，并配置 `service_client` 组件。选择 `backend: http` 或 `backend: mcp`，分别对应内置的 `@register("http")` 和 `@register("mcp")`。

`daemon_client` 是 Worker 到 Daemon 的内部通道。Worker 通过 `FlowLLMApp(daemon_client=...)` 传入已启动的客户端，并在退出时关闭它，无需为这条连接单独配置端口或令牌。

[应用源码](../../../flowllm/core/application.py)
