# 调用接口

[English](../../en/reference/01-api.md)

以[问候工具](../getting-started/02-first-tool.md)为例。CLI、HTTP 和 MCP 访问同一个正在运行的 `flowapp start` 服务。进程内 SDK 直接调用 Python 实例。

| 调用类型 | 远程 CLI | HTTP | MCP | 进程内 SDK |
| --- | --- | --- | --- | --- |
| `base` | 命令 | JSON | 工具调用 | `app.call()` |
| `stream` | 逐行输出 | SSE | 不发布 | `app.stream()` |
| `background`、`cron` | 不接受直接调用 | 不接受直接调用 | 不发布 | 开启调度器后自动触发 |
| `manage_service` | 管理员 | 管理员 | 不发布 | 常规嵌入不提供 |

服务模式下由 Worker 自动运行后台和定时 Job。远程工具必须已发布，且调用者有权限。完整规则见[配置参考](02-configuration.md)。

## CLI

```sh
flowapp help name=demo
flowapp demo name=Flow
```

`key=value` 先按 JSON 解析，解析失败时保留字符串。用点号表示嵌套字段。给列表、对象和包含空格的参数加 shell 引号，例如 `'sections=["cpu","memory"]'`。需要把数字传作字符串时写 `'name="123"'`。

| 命令 | 在哪里执行 |
| --- | --- |
| `flowapp start` | 本地创建受管服务 |
| `flowapp start job=demo name=Flow` | 本地执行一次普通 Job，不连接已有服务 |
| `flowapp build skill` | 本地调用 `build_skill`，写入文件 |
| `flowapp plugins list`、`flowapp plugins inspect NAME` | 读取当前 Python 环境里的插件 |
| `flowapp daemon status`、`restart`、`stop` | 通过本地工作区联系 Daemon，重启需提供 `request_key` |
| `flowapp demo name=Flow` | 将 Job 名和参数发给 HTTP 服务 |

`config` 指定 YAML 文件。远程调用时，CLI 从文件读取连接配置。使用 `start job=...` 时，`service`、`jobs` 等应用配置项用于初始化本地应用，其余参数交给 Job。业务参数与命令行选项重名时可改用 HTTP 或 SDK。

普通调用返回 JSON，`success=false` 时 CLI 退出码为 1。流式调用直接输出每条 `data: ` 后面的内容。

## HTTP

```sh
curl --json '{"name":"Flow"}' http://127.0.0.1:8080/demo
```

请求格式为 `POST /<job_name>`，请求体为 JSON 对象，空请求体等价于 `{}`。启用认证后附带 `Authorization: Bearer <token>`。Python 的 `Request` 模型默认去除字符串首尾空白并拒绝未知字段。像 `demo` 这样在 YAML 中声明 `parameters` 的 Job 使用 JSON Schema 校验，会保留空白，默认拒绝额外字段。

### 响应字段

| 字段 | 含义 |
| --- | --- |
| `success` | 本次 Job 是否成功 |
| `answer` | 业务结果，示例为 `"Hello, Flow!"`。失败时为 `null` |
| `metadata` | 进入执行阶段后包含 `job`、`request_id`、`execution_id`、`worker_id`、`phase` 和 `duration_ms` 等 |
| `metadata.error` | 失败时的 `code`、`message` 与 `retryable` |

普通成功响应为 HTTP 200。服务重启请求成功受理返回 202，仍要查询新 Worker 的就绪状态。

### SSE

对已发布的 `stream` Job 发起 POST，客户端使用 `text/event-stream` 读取。以下是[逐词输出](../guides/02-jobs.md)的示意。

```text
data: {"event":"data","data":"Hello"}

data: {"event":"data","data":"Flow"}

data: [DONE]
```

空闲期间可能收到 `: ping`。流开始后的错误以 `event="error"` 的数据块发送，结束标记只表示流已结束。SDK 对应的结束事件是 `done`。

## MCP

默认路径 `/mcp`，传输方式为 Streamable HTTP。示例只发布 `demo`。以下代码在本机默认配置下运行。

```python
import asyncio
from fastmcp import Client


async def main():
    async with Client("http://127.0.0.1:8080/mcp") as client:
        print([tool.name for tool in await client.list_tools()])
        result = await client.call_tool("demo", {"name": "Flow"})
        print(result.structured_content["answer"])


asyncio.run(main())
```

工具名为 `service.mcp.prefix` 与原始 Job 名直接拼接。默认前缀为空。客户端额外添加别名时，以工具发现结果为准。工具调用失败时检查客户端异常或错误标记。

## Python SDK

```python
import asyncio
from flowapp import FlowApp


async def main():
    async with FlowApp() as app:
        result = await app.call("demo", name="Flow")
        print(result.answer if result.success else result.metadata["error"])


asyncio.run(main())
```

`app.call()` 返回 `Response`，用 `result.model_dump(mode="json")` 转为字典。流式调用应遍历 `app.stream()`。远程 Python 客户端见[嵌入已有应用](../guides/04-embedding.md)。

## 常见错误

| HTTP 状态 | `metadata.error.code` | 处理建议 |
| --- | --- | --- |
| 400 | `unsupported_action` 等未单独映射的错误 | 核对动作与对象类型 |
| 401 / 403 | `unauthenticated` / `forbidden` | 检查身份凭证或操作权限 |
| 404 | `not_found` | 检查工具、目标和当前调用者可见范围 |
| 409 | `request_conflict`、`stale_worker` | 核对请求键和当前 Worker |
| 413 | `too_large` | 减小通过 Daemon 通道传输的数据或单条结果的大小 |
| 422 | `invalid_request` | 查看错误字段，用 `help name=...` 核对参数 |
| 429 | `queue_full` | 查询任务队列，等待容量释放 |
| 500 | `internal_error` | 按执行 ID 查日志 |
| 503 | `not_started`、`daemon_unavailable`、`draining` | 检查守护进程和就绪状态 |
| 504 | `outcome_unknown` | 先查操作结果，避免重复提交 |

[HTTP 实现](../../../flowllm/services/http.py) · [内置工具](03-builtin-jobs.md) · [文档首页](../index.md)
