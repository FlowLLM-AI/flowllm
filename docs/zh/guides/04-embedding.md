# 嵌入已有应用

[English](../../en/guides/04-embedding.md)

在 Python 服务或 Agent 中导入 [FlowDemo](../../../flowdemo/flowdemo/__init__.py)，就能在当前进程里运行同一个应用。宿主控制启动和关闭，默认不启动 Daemon 和调度器。

## 直接调用

[安装 FlowDemo](../getting-started/01-quickstart.md)。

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

输出为 `Hello, Flow!`。长期运行的宿主可在启动时 `await app.start()`，为多次请求复用同一个实例，在退出时 `await app.close()`。流式 Job 使用 [app.stream()](02-jobs.md)。

## 复用宿主已经打开的资源

`borrowed` 按组件类型和实例名匹配，宿主负责启动和关闭组件。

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

借用对象必须已经启动，且符合 Step 声明的组件类型。嵌套调用继承原调用者身份，宿主的 `scope` 只能进一步缩小权限。若只想运行一次查询，保持默认 `scheduler=False`。需要周期任务时，由选定的实例显式设置 `scheduler=True`，避免每个副本重复执行。

宿主设置了 `scope` 时，自动 Job 也必须在允许范围内。默认装配时检查全部组件依赖，指定 `lazy_components=True` 可等到首次执行对应 Job 再加载。按需加载时，`manage_components` 列出已配置的实例，执行 `health` 或 `stats` 时才启动选中的组件及其依赖。调用 `call` 或 `stream` 时把目标名放在第一个位置，业务参数就能使用 `job_name`，例如 `await app.call("lookup", job_name="report")`。

## 连接已运行的应用

要从 Python 访问已有服务，请使用下面的 HTTP 或 MCP 客户端。在终端 A 执行 `flowdemo start`，在终端 B 运行脚本。本机默认无需令牌。服务开启鉴权时，在终端 B 设置 `FLOWLLM_TOKEN`。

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

| 客户端 | `list_actions()` | `call()` |
| --- | --- | --- |
| `HttpClient` | `list[dict]`，含名称、说明和参数。`help` 失败时抛出 `FlowError` | 用 Job 原名调用，检查 `Response.success`，失败时读取 `metadata["error"]` |
| `MCPClient` | `list[str]`，含工具前缀 | 用列表中的工具名调用，返回结构化内容（`dict` 或 `None`），工具报错时抛出异常 |

两个客户端默认读取 `FLOWLLM_TOKEN`。连接失败会抛出异常。如果为此示例启动了服务，用 `flowdemo daemon stop` 关闭。

[插件开发](05-plugins.md) · [应用源码](../../../flowllm/core/application.py) · [文档首页](../index.md)
