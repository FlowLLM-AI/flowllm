# 快速开始

[English](../../en/getting-started/01-quickstart.md)

在 Linux 或 macOS 上打开两个终端，使用同一个 Python 3.11+ 环境。**第一次只需运行每一步的第一个代码块。** 表格里的示例按需选用。

## 1. 安装 FlowLLM 和 FlowDemo

在终端 A 执行。`-e` 表示可编辑安装，修改 Python 源码后，重启服务就能看到变化。

<!-- example setup -->

```sh
git clone https://github.com/FlowLLM-AI/flowllm.git
cd flowllm
pip install -e . -e ./flowdemo
```

如果已经进入仓库根目录，可以用下表中的一条命令替换最后一行。

| 场景 | 安装命令 | 说明 |
| --- | --- | --- |
| 指定 Python 环境 | `python -m pip install -e . -e ./flowdemo` | 使用当前 `python` 对应的 pip |
| 新建虚拟环境 | `python3 -m venv .venv && source .venv/bin/activate && pip install -e . -e ./flowdemo` | 终端 B 也要在仓库根目录执行 `source .venv/bin/activate` |
| 已安装 uv | `uv pip install -e . -e ./flowdemo` | 在已激活的虚拟环境中安装 |
| 普通安装 | `pip install . ./flowdemo` | 安装源码副本，修改源码后需要重新安装 |
| 开发和测试 | `pip install -e '.[dev]' -e ./flowdemo` | 同时安装测试、类型检查和格式化工具 |

## 2. 在终端 A 启动 FlowDemo

<!-- example start -->

```sh
flowdemo start
```

保持终端 A 运行。服务默认监听 `http://127.0.0.1:8080`，本机无需令牌，工作区为启动目录下的 `.flowdemo/`。使用默认值时，直接跳到[第 3 步](#3-在终端-b-调用-greet)。

### 换地址、工作区或令牌

每次选一行。在终端 A 启动后，去终端 B 执行同一行的命令。要复用同一个端口或工作区，先在终端 A 按 `Ctrl+C` 停止当前服务。

| 场景 | 终端 A 启动 | 终端 B 调用 |
| --- | --- | --- |
| 显式指定默认地址 | `flowdemo start service.host=127.0.0.1 service.port=8080` | `flowdemo greet name=Flow` |
| 8080 已被占用 | `flowdemo start service.port=8090` | `FLOWLLM_URL=http://127.0.0.1:8090 flowdemo greet name=Flow` |
| 同时运行第二个实例 | `flowdemo start workspace.root=.demo2 service.port=8091` | `FLOWLLM_URL=http://127.0.0.1:8091 flowdemo greet name=Flow` |
| 用 JSON 一次设置多个字段 | `flowdemo start 'service={"host":"127.0.0.1","port":8090}'` | `FLOWLLM_URL=http://127.0.0.1:8090 flowdemo greet name=Flow` |
| 启用令牌鉴权 | `FLOWLLM_TOKEN='<token>' flowdemo start` | `FLOWLLM_TOKEN='<token>' flowdemo greet name=Flow` |
| 自定义服务端令牌变量 | `DEMO_TOKEN='<token>' flowdemo start service.token_env=DEMO_TOKEN` | `FLOWLLM_TOKEN='<token>' flowdemo greet name=Flow` |

`FLOWLLM_URL` 填服务根地址，省略 `/jobs/greet` 和 `/mcp`。命令前的变量只对这一次调用生效。想让后续命令都使用 8090，在终端 B 运行 `export FLOWLLM_URL=http://127.0.0.1:8090`，恢复默认时运行 `unset FLOWLLM_URL`。

鉴权示例中，用 `openssl rand -hex 32` 生成一次随机值，把两边的 `<token>` 都换成这个值。最后一行只改了服务端的变量名，客户端仍读取 `FLOWLLM_TOKEN`。跨机器访问需要鉴权，见[部署与鉴权](../operations/01-deployment.md)。

<details>
<summary>同时更换端口、指定工作区并启用鉴权</summary>

终端 A 在独立工作区启动服务。

```sh
FLOWLLM_TOKEN='<token>' flowdemo start service.host=127.0.0.1 service.port=8090 workspace.root=.demo2
```

终端 B 使用同一个令牌。下面的 CLI 和 HTTP 调用都会返回 `你好，Flow！`。

```sh
export FLOWLLM_URL=http://127.0.0.1:8090
export FLOWLLM_TOKEN='<token>'
flowdemo greet name=Flow language=zh
curl -H "Authorization: Bearer $FLOWLLM_TOKEN" --json '{"name":"Flow","language":"zh"}' "$FLOWLLM_URL/jobs/greet"
```

MCP 客户端连接 `http://127.0.0.1:8090/mcp`，用同一个 Bearer 令牌调用 `greet`，传入 `{"name":"Flow","language":"zh"}`。第 3 步的 Python MCP 示例会直接读取上面的环境变量。

用完后，在启动目录执行 `flowdemo daemon stop workspace.root=.demo2`，再在终端 B 执行 `unset FLOWLLM_URL FLOWLLM_TOKEN`。

</details>

### 控制哪些接口可以调用 `greet`

| 场景 | 终端 A 启动 | 效果 |
| --- | --- | --- |
| 本机匿名用户只开放 `greet` | `flowdemo start 'access.roles.public.jobs={"greet":{}}'` | 匿名用户只能调用 `greet` |
| 只限制 MCP 的工具列表 | `flowdemo start jobs.languages.exposure=http` | MCP 只列出 `greet`，CLI 和 HTTP 仍可调用 `languages` |
| 更换 MCP 路径 | `flowdemo start service.mcp.path=/tools` | MCP 客户端连接 `http://127.0.0.1:8080/tools` |
| 给 MCP 工具加前缀 | `flowdemo start service.mcp.prefix=demo_` | MCP 调用 `demo_greet`，CLI 和 HTTP 仍用 `greet` |
| 关闭 MCP | `flowdemo start service.mcp.enabled=false` | 仍可用 CLI 和 HTTP 调用 `greet` |

<details>
<summary>用 YAML 保存配置，再从命令行覆盖端口</summary>

把下面的内容保存为仓库根目录下的 `app.yaml`。两个终端都从该目录执行命令。

```yaml
workspace: {root: .demo2}
service:
  port: 8090
  mcp:
    prefix: demo_
jobs:
  languages: {exposure: http}
```

| 场景 | 终端 A 启动 | 终端 B 调用 |
| --- | --- | --- |
| 共用配置文件 | `flowdemo start --config app.yaml` | `flowdemo greet --config app.yaml name=Flow` |
| 临时覆盖文件中的端口 | `flowdemo start --config app.yaml service.port=8091` | `FLOWLLM_URL=http://127.0.0.1:8091 flowdemo greet --config app.yaml name=Flow` |

启动时，命令行参数优先于 YAML。调用时，`FLOWLLM_URL` 优先于文件中的地址。用 `flowdemo daemon stop --config app.yaml` 停止这个工作区的服务。[更多配置项](../reference/02-configuration.md)

</details>

## 3. 在终端 B 调用 `greet`

<!-- example run -->

```sh
flowdemo greet name=Flow
```

返回结果中的 [`answer` 字段](../reference/01-api.md#响应字段) 为 `Hello, Flow!`。`greet` 接受两个可选参数，`name` 默认为 `flowllm`，`language` 默认为 `en`，也可以选 `zh`。

| 场景 | 命令 | `answer` 或文件内容 |
| --- | --- | --- |
| 全部使用默认值 | `flowdemo greet` | `Hello, flowllm!` |
| 只改语言 | `flowdemo greet language=zh` | `你好，flowllm！` |
| 指定英文 | `flowdemo greet name=Flow language=en` | `Hello, Flow!` |
| 指定中文 | `flowdemo greet name=Flow language=zh` | `你好，Flow！` |
| 名字包含空格 | `flowdemo greet 'name=Flow User'` | `Hello, Flow User!` |
| 把数字当作名字 | `flowdemo greet 'name="123"'` | `Hello, 123!` |
| 保存问候语 | `flowdemo greet name=Flow --output greeting.txt` | 文件内容为 `Hello, Flow!`，`answer` 返回 `greeting.txt` |
| 不启动服务，直接运行一次 | `flowdemo run greet name=Flow language=zh` | `你好，Flow！` |
| 本地运行并保存结果 | `flowdemo run greet name=Flow --output greeting.txt` | 写入 `greeting.txt` 后退出 |

CLI 会先把 `key=value` 中的值当作 JSON 解析。如果名字全是数字，请保留数字两边的双引号。`name` 不能为空。默认配置下，可用 `flowdemo help name=greet` 查看参数，用 `flowdemo languages` 查看支持的语言。

### 四种接入方式

把 `language` 设为 `zh` 后，CLI 和 HTTP 返回的 JSON 中，`answer` 为 `你好，Flow！`。MCP 和 Python SDK 示例直接打印这句问候。

以下示例使用第 2 步的默认配置。CLI、HTTP 和 MCP 连接终端 A 的服务。

#### CLI

```sh
flowdemo greet name=Flow language=zh
```

#### HTTP

开启鉴权时，给 `curl` 加上 `-H "Authorization: Bearer $FLOWLLM_TOKEN"`。

```sh
curl --json '{"name":"Flow","language":"zh"}' \
  "${FLOWLLM_URL:-http://127.0.0.1:8080}/jobs/greet"
```

#### MCP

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

#### Python SDK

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

### 生成 Skill，接入 Agent

保持服务运行，在终端 B 执行以下命令。将 `skills/flowdemo/` 目录放入 Agent 的技能目录，并为它配置 CLI 或 MCP 访问权限。

```sh
flowdemo build_skill language=zh --output skills/flowdemo/SKILL.md
```

> 用 FlowDemo 查询支持的语言，然后用中文问候 Flow。

生成的指南列出当前身份可用的命令和对应的 MCP 工具。Agent 可以先调用 `languages`，再调用 `greet` 得到 `你好，Flow！`。[接入 Agent](04-agent.md)

### 查看状态与停止

在服务启动目录执行。自定义工作区时加上相同的 `workspace.root=…`。

```sh
flowdemo daemon status
flowdemo daemon stop
```

[开发第一个应用](02-first-app.md) · [生成 Skill](03-skill.md) · [文档首页](../index.md)
