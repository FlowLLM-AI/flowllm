# FlowDemo

[English](README.md)

FlowDemo 是用 FlowLLM 开发的双语问候应用。`languages` 和 `greet` 两个 Job 共用一个 [Greeter 组件](flowdemo/greetings.py)和一份[应用配置](flowdemo/default.yaml)。

## 快速开始

在 Linux 或 macOS 上打开两个终端，使用同一个 Python 3.11+ 环境。

**1. 从 FlowLLM 仓库根目录安装**

```sh
pip install -e . -e ./flowdemo
```

**2. 在终端 A 启动 FlowDemo，保持运行**

```sh
flowdemo start
```

**3. 在终端 B 调用 `greet`**

```sh
flowdemo greet name=Flow
```

你会在 `answer` 中看到 `Hello, Flow!`。[更多安装、启动和调用示例](../docs/zh/getting-started/01-quickstart.md)

## 四种接入方式

把 `language` 设为 `zh` 后，CLI 和 HTTP 返回的 JSON 中，`answer` 为 `你好，Flow！`。MCP 和 Python SDK 示例直接打印这句问候。

CLI、HTTP 和 MCP 使用终端 A 的服务。

### CLI

```sh
flowdemo greet name=Flow language=zh
```

### HTTP

开启鉴权时，给 `curl` 加上 `-H "Authorization: Bearer $FLOWLLM_TOKEN"`。

```sh
curl --json '{"name":"Flow","language":"zh"}' \
  "${FLOWLLM_URL:-http://127.0.0.1:8080}/jobs/greet"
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

## 生成 Skill 和接入 Agent

```sh
flowdemo build_skill language=zh --output skills/flowdemo/SKILL.md
```

把 `skills/flowdemo/` 复制到 Agent 的技能目录，配置 CLI 或 MCP 后，让它查询支持的语言并用中文问候 Flow。完成后在启动目录执行 `flowdemo daemon stop`。

[启动参数与鉴权](../docs/zh/operations/01-deployment.md) · [开发第一个应用](../docs/zh/getting-started/02-first-app.md) · [CLI、MCP、HTTP 和 Python SDK](../docs/zh/reference/01-api.md)


## FlowLLM 0.4.6 部署

用 `flowdemo config check --config app.yaml` 检查配置，用 `flowdemo config explain --role viewer` 查看权限。执行 `flowdemo start service.web.enabled=true service.web.auth.type=anonymous` 可在本机试用内置页面。升级到 0.4.6 时使用新实例，详见[配置参考](https://flowllm-ai.github.io/flowllm/docs/zh/reference/02-configuration/)。
