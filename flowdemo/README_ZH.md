# FlowDemo

[English](README.md)

FlowDemo 是用 FlowLLM 开发的双语问候应用。`languages` 和 `greet` 两个 Job 共用一个 [Greeter 组件](flowdemo/greetings.py)和一份[应用配置](flowdemo/default.yaml)。

## 安装并启动

从 FlowLLM 仓库根目录执行，保持终端 A 运行。

```sh
pip install -e . -e ./flowdemo
```

```sh
# HTTP  http://127.0.0.1:8080
# MCP   http://127.0.0.1:8080/mcp
# 可选：本机默认免鉴权。启用鉴权时取消下一行注释并替换令牌
# export FLOWLLM_TOKEN="<your-private-token>"

# 地址和端口均可选。使用默认值时可简写为 flowdemo start
flowdemo start service.host=127.0.0.1 service.port=8080
```

**只在本机使用时，默认无需 token。** 服务端设置 `FLOWLLM_TOKEN` 或配置角色令牌后，每次远程调用都必须带有效 token，包括健康检查。CLI 自动读取环境变量，HTTP 和 MCP 使用 `Authorization: Bearer <token>`。监听非回环地址必须启用鉴权。

要同时运行其他应用，可以用 `flowdemo start service.host=127.0.0.1 service.port=8090` 启动本例，在终端 B 执行 `export FLOWLLM_URL=http://127.0.0.1:8090`。

终端 B 使用同一个 Python 环境。

```sh
# 可选：改了地址或端口时，填服务根地址
# export FLOWLLM_URL="http://127.0.0.1:8080"
# 仅在服务启用鉴权时必填，使用服务端认可的令牌
# export FLOWLLM_TOKEN="<your-private-token>"

flowdemo health_check
flowdemo languages
flowdemo greet name=Flow
```

确认 `answer.ready=true`。后两条命令的 `answer` 分别是 `["en", "zh"]` 和 `Hello, Flow!`。

## 四种接入方式

把刚才的问候换成中文。下面四个示例任选一个，都会得到 **你好，Flow！**

CLI、HTTP 和 MCP 使用终端 A 的服务。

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

## 生成 Skill 和接入 Agent

```sh
flowdemo build_skill language=zh --output skills/flowdemo/SKILL.md
```

把 `skills/flowdemo/` 复制到 Agent 的技能目录，配置 CLI 或 MCP 后，让它查询支持的语言并用中文问候 Flow。完成后在启动目录执行 `flowdemo daemon stop`。

[启动参数与鉴权](../docs/zh/operations/01-deployment.md) · [开发第一个应用](../docs/zh/getting-started/02-first-app.md) · [CLI、MCP、HTTP 和 Python SDK](../docs/zh/reference/01-api.md)
