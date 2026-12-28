# 调用接口

[English](../../en/reference/interfaces.md)

按照[快速开始](../start/quickstart.md#从源码安装并体验-flowdemo)在终端 A 运行 `flowdemo start`。下列 CLI、HTTP 和 MCP 示例可在终端 B 使用默认地址 `http://127.0.0.1:8080`。嵌入式 SDK 直接在 Python 进程内执行。

远程地址和令牌的配置见[部署指南](../guide/deployment.md)。HTTP 和 MCP 使用 Bearer 令牌，CLI 从环境读取 `FLOWDEMO_TOKEN`。

| 结果 | 远程 CLI | HTTP | MCP | 进程内 SDK |
| --- | --- | --- | --- | --- |
| 最终答案 | 命令 | JSON | 工具调用 | `app.call()` |
| 进度和最终答案 | `--stream` | SSE | 仅最终结果 | `app.stream()` |

CLI、HTTP 和 MCP 共用[公开任务](configuration.md)。同一任务可以选择两种响应方式。

## CLI

```sh
flowdemo help name=greet
flowdemo languages
flowdemo greet name=Flow
```

`key=value` 先按 JSON 解析，解析失败时保留字符串。用点号表示嵌套字段。给列表、对象和包含空格的参数加 shell 引号，例如 `'sections=["cpu","memory"]'`。需要把数字传作字符串时写 `'name="123"'`。

| 命令 | 在哪里执行 |
| --- | --- |
| `flowdemo start` | 本地创建受管服务 |
| `flowdemo run greet name=Flow` | 本地执行一次普通 Job，不连接已有服务 |
| `flowdemo greet name=Flow --output greeting.txt` | 客户端保存答案 |
| `flowdemo plugin list`、`flowdemo plugin list name=news` | 查看本地入口及插件清单 |
| `flowdemo daemon status`、`restart`、`stop` | 通过本地工作区联系 Daemon |
| `flowdemo greet name=Flow` | 将 Job 名和参数发给 HTTP 服务 |

本地调用的配置写在任务名前，如 `flowdemo run config=app.yaml greet name=Flow`。任务名后的参数交给任务处理。本地和远程 CLI 都要求 `enabled` 和 `expose` 开启。

CLI 默认只显示答案，加 `--json` 查看完整响应。调用失败时退出码非零。加 `--stream` 后进度写入标准错误，最终答案写入标准输出。

`--output FILE` 将字符串原样写入文件，其他最终答案按 JSON 写入。失败时原文件不变。`output=value` 这样的参数仍交给任务。

远程 CLI 依次选择 `--url`、`FLOWDEMO_URL`、本机发现的服务和默认地址。选定地址后若连接失败会直接报错。

## HTTP

<!-- example http -->

```sh
# Default local service
curl --json '{"name":"Flow"}' "${FLOWDEMO_URL:-http://127.0.0.1:8080}/jobs/greet"

# For authenticated services, use this command instead
# curl -H "Authorization: Bearer $FLOWDEMO_TOKEN" --json '{"name":"Flow"}' "${FLOWDEMO_URL:-http://127.0.0.1:8080}/jobs/greet"
```

向 `POST /jobs/<job_name>` 发送 JSON 对象。按需设置 `Authorization: Bearer <token>`。继承 `Request` 的模型拒绝未知字段。[GreetRequest](../../../examples/flowdemo/core/steps/greetings.py) 为所有调用入口提供相同的默认值和约束。

### 响应字段

| 字段 | 含义 |
| --- | --- |
| `success` | 本次 Job 是否成功 |
| `answer` | 业务结果，示例为 `"Hello, Flow!"`。失败时为 `null` |
| `metadata` | 进入执行阶段后包含 `job`、`request_id`、`execution_id`、`worker_id`、`phase` 和 `duration_ms` 等 |
| `metadata.error` | 失败时的 `code`、`message` 与 `retryable` |

普通成功响应为 HTTP 200。服务重启请求成功受理返回 202，仍要查询新 Worker 的就绪状态。

<details>
<summary><code>greet</code> 的完整响应</summary>

<!-- example response -->

```json
{
  "success": true,
  "answer": "Hello, Flow!",
  "metadata": {
    "job": "greet",
    "worker_id": "ab4cda5df9764129acfa1d0b12f70cfa",
    "execution_id": "9433cacb913c42cb9ba688af8626992b",
    "request_id": "45135da637db4e18bbcc243619f69d95",
    "phase": "call",
    "duration_ms": 0.059
  }
}
```

</details>

### SSE

在同一个 POST 请求上添加 `Accept: text/event-stream`。Step 可以主动发送进度。简单问候只返回结束事件。[流式示例](../concepts/jobs.md)

```text
data: {"event":"data","data":"Hello"}

data: {"event":"done","data":{"success":true,"answer":"Hello, Flow!","metadata":{}}}
```

示例省略执行元数据。最后一条 `done` 携带完整响应，包括错误。等待时可能收到 `: ping`。若流中断且没有收到 `done`，则无法确认结果。

## MCP

在 MCP 客户端选择 Streamable HTTP，填写 `http://127.0.0.1:8080/mcp`。选择工具 `greet`，传入 `{"name":"Flow"}`。如果服务启用了鉴权，再填写 Bearer Token。下面的 Python 示例会从环境变量读取地址和令牌。

<!-- example mcp -->

```python
import asyncio
import os
from fastmcp import Client

async def main():
    url = os.getenv("FLOWDEMO_URL") or "http://127.0.0.1:8080"
    token = os.getenv("FLOWDEMO_TOKEN") or None
    async with Client(url.rstrip("/") + "/mcp", auth=token) as client:
        print([tool.name for tool in await client.list_tools()])
        result = await client.call_tool("greet", {"name": "Flow"})
        print(result.structured_content["answer"])

asyncio.run(main())
```

工具名为 `service.mcp.prefix` 与原始 Job 名直接拼接。默认前缀为空。客户端额外添加别名时，以工具发现结果为准。工具调用失败时检查客户端异常或错误标记。

## Python SDK

SDK 在当前 Python 进程中创建应用，无需后台服务、端口或令牌。

<!-- example sdk -->

```python
import asyncio
from flowdemo import FlowDemo

async def main():
    async with FlowDemo() as app:
        result = await app.call("greet", name="Flow")
        print(result.answer if result.success else result.metadata["error"])

asyncio.run(main())
```

`app.call()` 返回 `Response`，用 `result.model_dump(mode="json")` 转为字典。流式调用应遍历 `app.stream()`。远程 Python 客户端见[嵌入已有应用](../developers/embedding.md)。

## 常见错误

取消后返回 `metadata.error.code=cancelled`。取消当前执行不会关闭后续时间表。

| HTTP 状态 | `metadata.error.code` | 处理建议 |
| --- | --- | --- |
| 400 | `unsupported_action` 等未单独映射的错误 | 核对动作与对象类型 |
| 401 / 403 | `unauthenticated` / `forbidden` | 检查身份凭证或操作权限 |
| 404 | `not_found` | 检查工具、目标和当前调用者可见范围 |
| 409 | `stale_worker` | 核对当前 Worker ID 后再操作 |
| 413 | `too_large` | 减小通过 Daemon 通道传输的数据或单条结果的大小 |
| 422 | `invalid_request` | 查看错误字段，用 `help name=...` 核对参数 |
| 500 | `internal_error` | 按执行 ID 查日志 |
| 503 | `not_started`、`daemon_unavailable`、`draining` | 检查守护进程和就绪状态 |
| 504 | `outcome_unknown` | 先查操作结果，避免重复提交 |

## 同端口提供页面

在应用类中声明 `web_assets="flowdemo:static"`，安装包需包含 `index.html` 和静态资源。如果前面的服务仍在运行，先执行 `flowdemo daemon stop`。设置 `FLOWDEMO_TOKEN` 后运行 `flowdemo start service.web.enabled=true`，打开 `http://127.0.0.1:8080/`。浏览器用 `studio` 和服务令牌登录。页面和 CLI 共用 `/jobs/greet` 与服务令牌。浏览器响应精简了元数据。见[配置](configuration.md)和[页面示例](../start/web.md)。

[HTTP 实现](https://github.com/agentscope-ai/ReMe/blob/2aaccbc5da113cd813ae5f73f0cf898691d8f4a3/reme/app/services/http/server.py) · [内置 Job](builtin-jobs.md) · [文档首页](../index.md)
