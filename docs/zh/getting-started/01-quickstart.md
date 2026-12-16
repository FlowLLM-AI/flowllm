# 快速开始

[English](../../en/getting-started/01-quickstart.md)

这里用随仓库提供的 FlowDemo 演示完整流程。在 Linux 或 macOS 上使用 Python 3.11 及以上版本。两个终端使用同一个 Python 环境。

**1. 从源码安装**

<!-- example setup -->

```sh
git clone https://github.com/FlowLLM-AI/flowllm.git
cd flowllm
pip install -e . -e ./flowdemo
```

**2. 终端 A 启动服务，保持运行**

<!-- example start -->

```sh
# HTTP  http://127.0.0.1:8080
# MCP   http://127.0.0.1:8080/mcp
# 可选：本机默认免鉴权。启用鉴权时取消下一行注释并替换令牌
# export FLOWLLM_TOKEN="<your-private-token>"

# 地址和端口均可选。使用默认值时可简写为 flowdemo start
flowdemo start service.host=127.0.0.1 service.port=8080
```

`flowdemo start` 提供 `greet` 和 `languages`。`flowllm start` 只启动框架内置应用，适合用 `flowllm version` 检查框架。

**只在本机使用时，默认无需 token。** 服务端设置 `FLOWLLM_TOKEN` 或配置角色令牌后，每次远程调用都必须带有效 token，包括健康检查。CLI 自动读取环境变量，HTTP 和 MCP 使用 `Authorization: Bearer <token>`。监听非回环地址必须启用鉴权。

如需换端口，可先在启动目录执行 `flowdemo daemon stop`，再用 `flowdemo start service.host=127.0.0.1 service.port=8090 workspace_dir=.flowdemo` 启动服务。在终端 B 执行 `export FLOWLLM_URL=http://127.0.0.1:8090`。下面的 CLI、HTTP 和 MCP 示例都会使用这个地址。

**3. 终端 B 检查服务并调用**

<!-- example run -->

```sh
# 可选：改了地址或端口时，填服务根地址
# export FLOWLLM_URL="http://127.0.0.1:8080"
# 仅在服务启用鉴权时必填，使用服务端认可的令牌
# export FLOWLLM_TOKEN="<your-private-token>"

flowdemo health_check
flowdemo greet name=Flow
```

确认 `answer.ready` 为 `true`。第二条调用 `greet`，在 `answer` 中返回 `Hello, Flow!`。

成功响应节选 · [返回字段](../reference/01-api.md#响应字段)

```json
{
  "success": true,
  "answer": "Hello, Flow!",
  "metadata": { "job": "greet" }
}
```

## 四种接入方式

把刚才的问候换成中文。下面四个示例任选一个，都会得到 **你好，Flow！**

CLI、HTTP 和 MCP 使用终端 A 的服务。可用 `flowdemo languages` 查看支持的语言。

### CLI

```sh
flowdemo greet name=Flow language=zh
```

### HTTP

开启鉴权时，给 `curl` 加上 `-H "Authorization: Bearer $FLOWLLM_TOKEN"`。

```sh
curl --json '{"name":"Flow","language":"zh"}' \
  "${FLOWLLM_URL:-http://127.0.0.1:8080}/greet"
```

### MCP

通过 Streamable HTTP 调用 `greet`。已有 MCP 客户端时，直接传入 `{"name":"Flow","language":"zh"}` 即可。

```python
import asyncio
import os
from fastmcp import Client

async def main():
    url = os.getenv("FLOWLLM_URL") or "http://127.0.0.1:8080"
    token = os.getenv("FLOWLLM_TOKEN") or None
    async with Client(url.rstrip("/") + "/mcp", auth=token) as client:
        result = await client.call_tool("greet", {"name": "Flow", "language": "zh"})
        print(result.structured_content["answer"])

asyncio.run(main())
```

### Python SDK

在 Python 进程内直接调用，无需启动服务或配置 token。

```python
import asyncio
from flowdemo import FlowDemo

async def main():
    async with FlowDemo() as app:
        result = await app.call("greet", name="Flow", language="zh")
        print(result.answer)

asyncio.run(main())
```

[接口参数与更多示例](../reference/01-api.md) · [启动参数与鉴权示例](../operations/01-deployment.md)

## 生成 Skill，接入 Agent

保持服务运行，在终端 B 执行以下命令。将 `skills/flowdemo/` 目录放入 Agent 的技能目录，并为它配置 CLI 或 MCP 访问权限。

```sh
flowdemo build_skill language=zh --output skills/flowdemo/SKILL.md
```

> 用 FlowDemo 查询支持的语言，然后用中文问候 Flow。

生成的指南列出当前身份可用的命令和对应的 MCP 工具。Agent 可以先调用 `languages`，再调用 `greet` 得到 `你好，Flow！`。[接入 Agent](04-agent.md)

## 查看状态与停止

在服务启动目录执行。自定义工作区时加上相同的 `workspace_dir=…`。

```sh
flowdemo daemon status
flowdemo daemon stop
```

只想在本地执行一次时，运行 `flowdemo start job=greet name=Flow`。`start job=…` 会在当前进程执行后退出，不连接已运行的服务。

[开发第一个应用](02-first-app.md) · [生成 Skill](03-skill.md) · [文档首页](../index.md)
