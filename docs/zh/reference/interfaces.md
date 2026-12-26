# 调用接口

[English](../../en/reference/interfaces.md)

**终端 A** 启动服务并保持运行。用默认值时也可以直接执行 `flowdemo start`。

```sh
# HTTP  http://127.0.0.1:8080
# MCP   http://127.0.0.1:8080/mcp
# 可选：本机默认免鉴权。启用鉴权时取消下一行注释并替换令牌
# export FLOWLLM_TOKEN="<your-private-token>"

# 地址和端口均可选。使用默认值时可简写为 flowdemo start
flowdemo start service.host=127.0.0.1 service.port=8080
```

默认只监听本机 `http://127.0.0.1:8080`，未配置鉴权时无需 token。服务端设置 `FLOWLLM_TOKEN` 或配置角色令牌后，所有远程请求都要带有效 token，包括健康检查。CLI 从环境变量读取，HTTP 和 MCP 使用 Bearer 认证。监听非回环地址必须配置鉴权。

更换地址或端口时，将终端 B 的 `FLOWLLM_URL` 设为服务根地址（不带末尾的 `/`）。独立的 MCP 客户端需要单独配置新地址和 `/mcp` 路径。详见[启动参数与鉴权](../guide/deployment.md)。

**终端 B** 在启用鉴权时先设置 `FLOWLLM_TOKEN`，然后用 `flowdemo health_check` 确认 `answer.ready=true`。以下四种方式都调用 `greet`。使用进程内 SDK 时可以跳过启动和健康检查。

| 调用类型 | 远程 CLI | HTTP | MCP | 进程内 SDK |
| --- | --- | --- | --- | --- |
| `json` | 命令 | JSON | 工具调用 | `app.call()` |
| `stream` | 逐行输出 | SSE | 不发布 | `app.stream()` |
| `manage_service` | 管理员 | 管理员 | 管理员 | 常规嵌入不提供 |

远程调用受[发布配置与身份权限](configuration.md)限制。

## CLI

```sh
# 可选：改了地址或端口时，填服务根地址
# export FLOWLLM_URL="http://127.0.0.1:8080"
# 仅在服务启用鉴权时必填，使用服务端认可的令牌
# export FLOWLLM_TOKEN="<your-private-token>"

flowdemo help name=greet
flowdemo languages
flowdemo greet name=Flow
```

`key=value` 先按 JSON 解析，解析失败时保留字符串。用点号表示嵌套字段。给列表、对象和包含空格的参数加 shell 引号，例如 `'sections=["cpu","memory"]'`。需要把数字传作字符串时写 `'name="123"'`。

| 命令 | 在哪里执行 |
| --- | --- |
| `flowdemo start` | 本地创建受管服务 |
| `flowdemo run greet name=Flow` | 本地执行一次普通 Job，不连接已有服务 |
| `flowdemo build_skill --output SKILL.md` | 服务返回 Markdown，客户端保存到指定文件 |
| `flowdemo plugins list`、`flowdemo plugins inspect NAME` | 读取当前 Python 环境里的插件 |
| `flowdemo daemon status`、`restart`、`stop` | 通过本地工作区联系 Daemon，重启需提供 `request_key` |
| `flowdemo greet name=Flow` | 将 Job 名和参数发给 HTTP 服务 |

`--config FILE` 选择部署文件。远程客户端只读取服务地址和令牌变量名。`run JOB` 创建嵌入式应用，只能调用已启用且对外开放的 Job。命令中 Job 名后所有 `key=value` 参数都是业务输入。

普通调用返回 JSON，遇到 `success=false` 或 HTTP 错误时，CLI 退出码为 1。流式调用直接输出每条 `data: ` 后面的内容。

本地和远程 Job 共用 `--output 文件路径`。例如 `flowdemo greet name=Flow --output greeting.txt` 保存问候语，`flowdemo run languages --output languages.json` 保存 JSON 数组。字符串按原文写入，其他结果按 JSON 写入，流式调用按终端输出逐行写入。普通调用成功后，终端 JSON 的 `answer` 为文件路径。写入成功才替换目标文件。业务参数 `output=值` 仍原样传给 Job。

用 `FLOWLLM_URL` 指定机器后，远程 CLI 可以直接调用该服务。多套部署的应用在启动时选择 profile。本机 daemon 命令通过 `workspace.root`、`workspace.instance` 和可选的 `workspace.state_root` 定位服务。

## HTTP

<!-- example http -->

```sh
# 本机默认免鉴权
curl --json '{"name":"Flow"}' "${FLOWLLM_URL:-http://127.0.0.1:8080}/jobs/greet"

# 可选：开启鉴权时，改用下面这条命令
# curl -H "Authorization: Bearer $FLOWLLM_TOKEN" --json '{"name":"Flow"}' "${FLOWLLM_URL:-http://127.0.0.1:8080}/jobs/greet"
```

请求格式为 `POST /jobs/<job_name>`，请求体为 JSON 对象，空请求体等价于 `{}`。启用认证后附带 `Authorization: Bearer <token>`。Python 的 `Request` 模型默认去除字符串首尾空白并拒绝未知字段。`greet` 使用 [GreetRequest](../../../flowdemo/flowdemo/greetings.py)。在 YAML 中声明 `parameters` 的 Job 使用 JSON Schema 校验，会保留空白，默认拒绝额外字段。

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

对已发布的 `stream` Job 发起 POST，响应类型为 `text/event-stream`。[逐词输出示例](../concepts/jobs.md)

```text
data: {"event":"data","data":"Hello"}

data: {"event":"data","data":"Flow"}

data: [DONE]
```

空闲期间可能收到 `: ping`。流开始后的错误以 `event="error"` 的数据块发送，结束标记只表示流已结束。SDK 对应的结束事件是 `done`。

## MCP

在 MCP 客户端选择 Streamable HTTP，填写 `http://127.0.0.1:8080/mcp`。选择工具 `greet`，传入 `{"name":"Flow"}`。如果服务启用了鉴权，再填写 Bearer Token。下面的 Python 示例会从环境变量读取地址和令牌。

<!-- example mcp -->

```python
import asyncio
import os
from fastmcp import Client

async def main():
    url = os.getenv("FLOWLLM_URL") or "http://127.0.0.1:8080"
    token = os.getenv("FLOWLLM_TOKEN") or None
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

`manage_jobs` 取消一次执行后，普通调用返回 `metadata.error.code="cancelled"`，流式调用在 `[DONE]` 前发送错误事件。后续调度仍会继续。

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

## 同端口提供页面

在 Python 的 `AppSpec` 中声明 `web_assets="flowdemo:static"`，安装包需包含 `index.html` 和静态资源。执行 `flowdemo start service.web.enabled=true service.web.auth.type=anonymous`，在本机打开 `http://127.0.0.1:8080/`。页面以查看者身份请求 `/api/greet`，`/jobs/greet` 使用服务身份。两者返回格式相同，页面只返回必要的元数据。详见[配置](configuration.md)。 [动手试一试](../start/web.md)。

[HTTP 实现](../../../flowllm/services/http/server.py) · [内置 Job](builtin-jobs.md) · [文档首页](../index.md)
