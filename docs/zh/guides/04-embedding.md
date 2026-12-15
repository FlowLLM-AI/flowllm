# 嵌入已有应用

[English](../../en/guides/04-embedding.md)

如果 Python 服务已管理自己的进程和日志，可以直接创建应用实例。同一个进程内调用无需网络，也不会默认启动 Daemon 或调度器。

## 直接调用

安装[示例应用](../getting-started/01-quickstart.md)后运行以下代码。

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

输出为 `Hello, Flow!`。长期运行的宿主可在启动时 `await app.start()`，为多次请求复用同一个实例，在退出时 `await app.close()`。流式 Job 使用 [app.stream()](02-jobs.md)。

## 复用宿主已经打开的资源

`borrowed` 按组件类型和实例名匹配。下面的宿主把自己的内存采集组件借给内置工具 `machine_status`。应用退出后，组件仍然可用。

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

借用对象必须已经启动，且符合 Step 声明的组件类型。嵌套调用继承原调用者身份，宿主的 `scope` 只能进一步缩小权限。若只想运行一次查询，保持默认 `scheduler=False`。需要周期任务时，由选定的实例显式设置 `scheduler=True`，避免每个副本重复执行。

## 工具部署在另一个进程

使用 `flowllm.components` 中的客户端。先启动 `flowapp start`，再运行以下示例。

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

`HttpClient.call()` 返回 `Response`，适用于普通 JSON 调用。`MCPClient.call()` 使用连接中实际列出的工具名，成功时返回结构化内容。两个客户端均默认从 `FLOWLLM_TOKEN` 读取凭证。如果为此示例启动了服务，用 `flowapp daemon stop` 关闭。

[插件开发](05-plugins.md) · [应用源码](../../../flowllm/core/application.py) · [文档首页](../index.md)
