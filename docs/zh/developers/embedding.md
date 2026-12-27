# 嵌入 reme.app 应用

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

## 复用宿主已经打开的资源

可用 `pip install flowllm` 安装参考应用，也可复用源码环境里的 FlowLLM。`borrowed` 按组件类型与实例名匹配，由宿主管理生命周期。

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

宿主负责启动和关闭借用实例，实例类型必须符合声明。借用的 Machine 检查自身工作区所在的磁盘。独立创建的 `Machine()` 默认使用宿主的工作目录。单次查询保留 `scheduler=False`。共享存储时只让一个实例运行定时任务。

调用 `call` 或 `stream` 时将任务名作为位置参数，保留 `job_name` 用作业务字段。进程内调用属于可信代码。对外服务另行检查任务开放范围和令牌。

## 连接已运行的应用

要从 Python 访问已有服务，请使用下面的 HTTP 或 MCP 客户端。在终端 A 执行 `flowdemo start`，在终端 B 运行脚本。本机默认无需令牌。服务开启鉴权时，在终端 B 设置 `FLOWDEMO_TOKEN`。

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

| 客户端 | `list_actions()` | `call()` |
| --- | --- | --- |
| `HttpServiceClient` | `list[dict]`，列出 Job 摘要。`help` 失败时抛出 `FlowError` | 用 Job 原名调用，检查 `Response.success`，失败时读取 `metadata["error"]` |
| `MCPServiceClient` | `list[str]`，含工具前缀 | 用列表中的工具名调用，返回结构化内容（`dict` 或 `None`），工具报错时抛出异常 |

两个客户端显式指定远端服务的令牌变量，默认不发送令牌。连接失败会抛出异常。用 `flowdemo daemon stop` 关闭服务。

[Step](../concepts/steps.md) 调用其他服务时，声明 `Ref(BaseServiceClient)`，并配置 `service_client` 组件。选择 `backend: http` 或 `backend: mcp`，分别对应内置的 `@register("http")` 和 `@register("mcp")`。

`daemon_client` 是 Worker 到 Daemon 的内部通道。管理 Step 声明 `Ref(BaseDaemonClient)`，由 Worker 提供已启动的 `LocalDaemonClient`，无需为这条连接单独配置端口或令牌。

[插件开发](plugins.md) · [应用源码](https://github.com/agentscope-ai/ReMe/blob/ad7c0ddab389fd13e61849c92f5099cfaf4e6bb3/reme/app/core/application.py) · [文档首页](../index.md)
