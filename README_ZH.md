<h1 align="center">
  <a href="https://flowllm-ai.github.io/flowllm/zh/"><img src="docs/figure/logo.svg" alt="FlowLLM" width="440"></a>
</h1>

<p align="center">
  <strong>面向 AI Agent 的轻量级 Python 应用开发框架。</strong>
</p>

<p align="center">
  <a href="https://flowllm-ai.github.io/flowllm/docs/zh/getting-started/01-quickstart/"><img src="https://img.shields.io/badge/Python-3.11%2B-2577bd?style=flat-square&amp;logo=python&amp;logoColor=white" alt="Python 3.11+"></a>
  <a href="https://pypi.org/project/flowllm/"><img src="https://img.shields.io/pypi/v/flowllm?style=flat-square&amp;logo=pypi&amp;logoColor=white" alt="PyPI 版本"></a>
  <a href="https://pypi.org/project/flowllm/"><img src="https://img.shields.io/pypi/dm/flowllm?label=&amp;style=flat-square&amp;logo=pypi&amp;logoColor=white" alt="每月下载量"></a>
  <a href="https://github.com/FlowLLM-AI/flowllm/graphs/commit-activity"><img src="https://img.shields.io/github/commit-activity/m/FlowLLM-AI/flowllm?style=flat-square&amp;logo=github&amp;logoColor=white" alt="GitHub 每月提交量"></a>
  <a href="https://flowllm-ai.github.io/flowllm/zh/contributing/#克隆量徽章"><img src="./docs/figure/clones.svg" alt="GitHub 近 14 天克隆量"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/-Apache--2.0-2577bd?style=flat-square&amp;logo=apache&amp;logoColor=white" alt="Apache 2.0"></a>
  <br>
  <a href="https://flowllm-ai.github.io/flowllm/docs/zh/getting-started/03-skill/"><img src="https://img.shields.io/badge/-Agent_Skill-6753d5?style=flat-square&amp;logo=github&amp;logoColor=white" alt="生成 Agent Skill"></a>
  <a href="https://flowllm-ai.github.io/flowllm/docs/zh/"><img src="https://img.shields.io/badge/-%E4%B8%AD%E6%96%87%E6%96%87%E6%A1%A3-00877d?style=flat-square&amp;logo=readthedocs&amp;logoColor=white" alt="中文文档"></a>
  <a href="https://deepwiki.com/FlowLLM-AI/flowllm"><img src="https://img.shields.io/badge/DeepWiki-Ask_Devin-152E57?style=flat-square&amp;logo=readme&amp;logoColor=white" alt="在 DeepWiki 了解 FlowLLM"></a>
  <a href="https://flowllm-ai.github.io/flowllm/readme/"><img src="https://img.shields.io/badge/-English-2577bd?style=flat-square&amp;logo=googletranslate&amp;logoColor=white" alt="English"></a>
  <a href="https://flowllm-ai.github.io/flowllm/zh/readme/"><img src="https://img.shields.io/badge/-%E7%AE%80%E4%BD%93%E4%B8%AD%E6%96%87-df8014?style=flat-square&amp;logo=googletranslate&amp;logoColor=white" alt="简体中文"></a>
</p>

## 🧠 FlowLLM 是什么？

FlowLLM 帮助你开发和运行供 AI Agent 调用的 Python 应用。业务逻辑只写一次，就能按需通过 CLI、MCP、HTTP 或 Python SDK 调用。用一条命令生成 **`SKILL.md`**，让 Agent 知道应用能做什么、怎么用。

<img src="docs/figure/flowllm-design-animated.svg" width="100%" alt="FlowDemo 的问候功能提供 CLI、MCP、HTTP 和 Python SDK 四种入口，生成的 SKILL.md 指导 Agent 使用应用。">

| 能力 | 适合用来做什么 |
| --- | --- |
| 应用开发 | 将 Python 步骤组合成 Job，在应用内共享客户端、连接和配置 |
| [四种调用方式](https://flowllm-ai.github.io/flowllm/zh/#examples) | 让 Agent、终端和其他应用调用同一份业务逻辑 |
| 生成 Skill | 为每个应用生成一份指南，包含命令示例、参数和已发布的 MCP 工具 |
| 运行与调度 | 处理请求、流式返回结果、后台轮询或定时执行 |
| 独立任务 | 跟踪耗时计算的进度，在 Worker 重启后继续查询同一任务 |

## 🚀 快速开始

这里用随仓库提供的 FlowDemo 演示完整流程。在 Linux 或 macOS 上使用 Python 3.11 及以上版本。两个终端使用同一个 Python 环境。

**1. 从源码安装**

```sh
git clone https://github.com/FlowLLM-AI/flowllm.git
cd flowllm
pip install -e . -e ./flowdemo
```

**2. 终端 A 启动服务，保持运行**

```sh
# HTTP  http://127.0.0.1:8080
# MCP   http://127.0.0.1:8080/mcp
# 可选：本机默认免鉴权。启用鉴权时取消下一行注释并替换令牌
# export FLOWLLM_TOKEN="<your-private-token>"

# 地址和端口均可选。使用默认值时可简写为 flowdemo start
flowdemo start service.host=127.0.0.1 service.port=8080
```

`flowdemo start` 提供 `greet` 和 `languages`。`flowllm start` 只启动框架内置应用，可用 `flowllm version` 检查框架版本。[内置应用的四种调用示例](https://flowllm-ai.github.io/flowllm/docs/zh/reference/03-builtin-jobs/)

**只在本机使用时，默认无需 token。** 服务端设置 `FLOWLLM_TOKEN` 或配置角色令牌后，每次远程调用都必须带有效 token，包括健康检查。CLI 自动读取环境变量，HTTP 和 MCP 使用 `Authorization: Bearer <token>`。监听非回环地址必须启用鉴权。

如需换端口，可先在启动目录执行 `flowdemo daemon stop`，再用 `flowdemo start service.host=127.0.0.1 service.port=8090 workspace_dir=.flowdemo` 启动服务。在终端 B 执行 `export FLOWLLM_URL=http://127.0.0.1:8090`。下面的 CLI、HTTP 和 MCP 示例都会使用这个地址。

**3. 终端 B 检查服务并调用**

```sh
# 可选：改了地址或端口时，填服务根地址
# export FLOWLLM_URL="http://127.0.0.1:8080"
# 仅在服务启用鉴权时必填，使用服务端认可的令牌
# export FLOWLLM_TOKEN="<your-private-token>"

flowdemo health_check
flowdemo greet name=Flow
```

确认 `answer.ready` 为 `true`。第二条调用 `greet`，在 `answer` 中返回 `Hello, Flow!`。

成功响应节选 · [返回字段](https://flowllm-ai.github.io/flowllm/docs/zh/reference/01-api/#响应字段)

```json
{
  "success": true,
  "answer": "Hello, Flow!",
  "metadata": { "job": "greet" }
}
```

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

[接口参数与更多示例](https://flowllm-ai.github.io/flowllm/docs/zh/reference/01-api/) · [启动参数与鉴权示例](https://flowllm-ai.github.io/flowllm/docs/zh/operations/01-deployment/)

## 生成 Skill，接入 Agent

保持服务运行，在终端 B 执行以下命令。将 `skills/flowdemo/` 目录放入 Agent 的技能目录，并为它配置 CLI 或 MCP 访问权限。

```sh
flowdemo build_skill language=zh --output skills/flowdemo/SKILL.md
```

> 用 FlowDemo 查询支持的语言，然后用中文问候 Flow。

生成的指南列出当前身份可用的命令和对应的 MCP 工具。Agent 可以先调用 `languages`，再调用 `greet` 得到 `你好，Flow！`。[接入 Agent](https://flowllm-ai.github.io/flowllm/docs/zh/getting-started/04-agent/)

## 查看状态与停止

在服务启动目录执行。自定义工作区时加上相同的 `workspace_dir=…`。

```sh
flowdemo daemon status
flowdemo daemon stop
```

只想在本地执行一次时，运行 `flowdemo start job=greet name=Flow`。`start job=…` 会在当前进程执行后退出，不连接已运行的服务。

## 🛠️ 开发第一个应用

[FlowDemo](https://flowllm-ai.github.io/flowllm/zh/flowdemo/) 通过[应用配置](flowdemo/flowdemo/default.yaml)对外提供两个 Job。`languages` 查询支持的语言，`greet` 用指定语言问候用户。它们共用一个 [`Greeter` 组件](flowdemo/flowdemo/greetings.py)。

1. **写组件**。继承 `BaseComponent`，用 `@register("local")` 声明共享的 `Greeter`。
2. **写 Step**。继承 `BaseStep`，用 `@register("greet_step")` 命名，在 `execute()` 中通过 `Ref(Greeter)` 调用组件。
3. **定义应用**。在 `greetings.py` 的 `__all__` 中导出实现。继承 `Application`，用 `AppSpec` 指定配置文件，设置 `modules = (greetings,)`。
4. **组装 Job**。在 `default.yaml` 中创建组件实例，把 `greet_step` 放进 `greet`。重启服务后用 `flowdemo greet name=Flow` 验证。

[查看完整代码和配置](https://flowllm-ai.github.io/flowllm/docs/zh/getting-started/02-first-app/)

<!-- example tool -->

```python
@register("greet_step")
class GreetStep(BaseStep):
    input_model = GreetRequest
    greeter = Ref(Greeter)

    async def execute(self):
        ctx = self.context
        ctx.response.answer = self.greeter.greet(ctx.request.name, ctx.request.language)
```

## 🧩 FlowLLM 应用与相关项目

| GitHub 仓库 | 用途 | 应用实现 |
| --- | --- | --- |
| [Finance MCP](https://github.com/FlowLLM-AI/finance-mcp) | 下载财联社快讯和 Binance 现货分钟线，保存在本地。 | [基于 FlowLLM 构建](https://github.com/FlowLLM-AI/finance-mcp/blob/main/finance_mcp/app.py) |
| [AxonX](https://github.com/FlowLLM-AI/AxonX) | 运行量化研究实验，在 Studio 中比较回测结果。 | [AxonX 独立实现](https://github.com/FlowLLM-AI/AxonX/blob/main/axonx/app/core/application.py) |

## 📚 文档

| 想要完成的事 | 阅读入口 |
| --- | --- |
| 跑通第一个例子 | [快速开始](https://flowllm-ai.github.io/flowllm/docs/zh/getting-started/01-quickstart/) · [开发应用](https://flowllm-ai.github.io/flowllm/docs/zh/getting-started/02-first-app/) · [生成 Skill](https://flowllm-ai.github.io/flowllm/docs/zh/getting-started/03-skill/) · [接入 Agent](https://flowllm-ai.github.io/flowllm/docs/zh/getting-started/04-agent/) |
| 理解框架、扩展应用 | [架构](https://flowllm-ai.github.io/flowllm/docs/zh/architecture/) · [Step 与组件](https://flowllm-ai.github.io/flowllm/docs/zh/guides/01-steps/) · [Job 与调度](https://flowllm-ai.github.io/flowllm/docs/zh/guides/02-jobs/) · [独立任务](https://flowllm-ai.github.io/flowllm/docs/zh/guides/03-tasks/) |
| 集成到已有项目 | [嵌入应用](https://flowllm-ai.github.io/flowllm/docs/zh/guides/04-embedding/) · [插件开发](https://flowllm-ai.github.io/flowllm/docs/zh/guides/05-plugins/) |
| 查询参数 | [调用接口](https://flowllm-ai.github.io/flowllm/docs/zh/reference/01-api/) · [配置](https://flowllm-ai.github.io/flowllm/docs/zh/reference/02-configuration/) · [内置 Job](https://flowllm-ai.github.io/flowllm/docs/zh/reference/03-builtin-jobs/) |
| 管理服务 | [部署与鉴权](https://flowllm-ai.github.io/flowllm/docs/zh/operations/01-deployment/) · [监控与排查](https://flowllm-ai.github.io/flowllm/docs/zh/operations/02-observability/) |

## 🤝 参与贡献

遇到问题、建议新功能或咨询用法，请[提交 Issue](https://github.com/FlowLLM-AI/flowllm/issues/new/choose)。提交代码、示例或文档前，请阅读[贡献指南](https://flowllm-ai.github.io/flowllm/zh/contributing/)。安全问题请[私密报告](https://github.com/FlowLLM-AI/flowllm/security/advisories/new)。

## 📄 许可证

你可以按照 [Apache License 2.0](LICENSE) 的条款使用、修改和分发 FlowLLM。
