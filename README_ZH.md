<h1 align="center">
  <a href="https://flowllm-ai.github.io/flowllm/zh/"><img src="docs/figure/logo.svg" alt="FlowLLM" width="440"></a>
</h1>

<p align="center">
  <strong>reme.app 框架的参考应用，内置主机指标插件。</strong>
</p>

<p align="center">
  <a href="https://flowllm-ai.github.io/flowllm/zh/start/quickstart/"><img src="https://img.shields.io/badge/Python-3.11%2B-2577bd?style=flat-square&amp;logo=python&amp;logoColor=white" alt="Python 3.11+"></a>
  <a href="https://pypi.org/project/flowllm/"><img src="https://img.shields.io/pypi/v/flowllm?style=flat-square&amp;logo=pypi&amp;logoColor=white" alt="PyPI 版本"></a>
  <a href="https://pypi.org/project/flowllm/"><img src="https://img.shields.io/pypi/dm/flowllm?label=&amp;style=flat-square&amp;logo=pypi&amp;logoColor=white" alt="每月下载量"></a>
  <a href="https://github.com/FlowLLM-AI/flowllm/graphs/commit-activity"><img src="https://img.shields.io/github/commit-activity/m/FlowLLM-AI/flowllm?style=flat-square&amp;logo=github&amp;logoColor=white" alt="GitHub 每月提交量"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/-Apache--2.0-2577bd?style=flat-square&amp;logo=apache&amp;logoColor=white" alt="Apache 2.0"></a>
  <br>
  <a href="https://flowllm-ai.github.io/flowllm/zh/guide/skill/"><img src="https://img.shields.io/badge/-Agent_Skill-6753d5?style=flat-square&amp;logo=github&amp;logoColor=white" alt="编写 Agent Skill"></a>
  <a href="https://flowllm-ai.github.io/flowllm/zh/start/overview/"><img src="https://img.shields.io/badge/-Chinese_Docs-00877d?style=flat-square&amp;logo=readthedocs&amp;logoColor=white" alt="中文文档"></a>
  <a href="https://deepwiki.com/FlowLLM-AI/flowllm"><img src="https://img.shields.io/badge/DeepWiki-Ask_Devin-152E57?style=flat-square&amp;logo=readme&amp;logoColor=white" alt="在 DeepWiki 了解 FlowLLM"></a>
  <a href="https://flowllm-ai.github.io/flowllm/developers/readme/"><img src="https://img.shields.io/badge/-English-2577bd?style=flat-square&amp;logo=googletranslate&amp;logoColor=white" alt="English"></a>
  <a href="https://flowllm-ai.github.io/flowllm/zh/developers/readme/"><img src="https://img.shields.io/badge/-Simplified_Chinese-df8014?style=flat-square&amp;logo=googletranslate&amp;logoColor=white" alt="简体中文"></a>
</p>

## FlowLLM 是什么？

FlowLLM 是基于 `reme.app` 的参考应用。它只提供应用配置和 Machine 插件。这里的开发手册教你用 `from reme.app import Application` 构建自己的应用，通过 CLI、HTTP、MCP 和 Python SDK 运行同一份业务代码。框架随 `reme-ai` 一起发布。

通过 `flowdemo help name=greet` 或 MCP 工具列表查看在线服务的参数。手写的 **`SKILL.md`** 可以教 Agent 何时调用这些工具。

<img src="docs/figure/flowllm-design-animated.svg" width="100%" alt="FlowDemo 的问候功能提供 CLI、MCP、HTTP 和 Python SDK 四种入口，手写的 SKILL.md 指导 Agent 使用应用。">

## 为什么用 FlowLLM？

[Finance MCP](https://github.com/FlowLLM-AI/finance-mcp) 同样基于 `reme.app` 开发。当你问 Agent「最近 5 条财联社快讯是什么？」时，它可以调用 `news_read` 来查询。

- **在终端复现 Agent 的调用。** Agent 通过 MCP 查快讯时，你可以用 `finance-mcp news_read source=cls limit=5` 复现这次查询。两个入口执行[同一份 Python 代码](https://github.com/FlowLLM-AI/finance-mcp/blob/main/finance_mcp/plugins/news/steps/query.py)。
- **参数只定义一次。** 请求模型既负责校验 `source` 和 `limit`，也用于生成 CLI 帮助和 MCP 参数说明。
- **按任务控制开放范围。** [新闻插件](https://github.com/FlowLLM-AI/finance-mcp/blob/main/finance_mcp/plugins/news/plugin.yaml)公开 `news_read` 和 `news_read_changes`。手动下载默认只供内部调用，部署者可用 `expose: true` 开放。
- **让服务定时采集，Agent 按需查询。** 通过[调度器](https://flowllm-ai.github.io/flowllm/zh/concepts/jobs/#为已有-job-配置调度)，Finance MCP 每 5 分钟采集一次快讯。Agent 随时可以查本地数据，无需等待新一轮下载。

## 快速开始

[FlowDemo](https://flowllm-ai.github.io/flowllm/zh/start/flowdemo/) 是一个用来练习的双语问候应用。默认提供两个 **Job**，`languages` 列出支持的语言，`greet` 用指定语言问候用户。

在 Linux 或 macOS 上打开两个终端，使用同一个 Python 3.11+ 环境。运行示例无需模型或 API Key。

下面的命令会安装 FlowDemo、依赖的 `reme-ai[core]>=0.5.0,<0.6` 包和可选的 [News 插件](https://flowllm-ai.github.io/flowllm/zh/developers/plugins/)。FlowDemo 和 FlowLLM 都可以选用 News，默认不加载。若要验证当前工作区里的框架改动，先完成[源码安装](https://flowllm-ai.github.io/flowllm/zh/developers/contributing/)。

**终端 A · 安装并启动 FlowDemo**

```sh
git clone https://github.com/FlowLLM-AI/flowllm.git
cd flowllm
pip install -e ./examples
```

```sh
flowdemo start
```

保持终端 A 运行。服务默认监听 `http://127.0.0.1:8080`。

**终端 B · 发出第一次请求**

```sh
flowdemo greet name=Flow
```

CLI 输出 `Hello, Flow!`。试试换成自己的名字。加 `--json` 可查看完整响应。

[安装选项与端口设置](https://flowllm-ai.github.io/flowllm/zh/start/quickstart/) · [在浏览器里试试](https://flowllm-ai.github.io/flowllm/zh/start/web/) · [查看交互示例](https://flowllm-ai.github.io/flowllm/zh/#examples)

## 让 Agent 使用 FlowDemo

先在终端 B 查看在线服务的输入参数，再接入 Agent。

```sh
flowdemo help name=greet
```

让 Agent 可以在终端运行 `flowdemo`，或连接 `http://127.0.0.1:8080/mcp`。也可安装下方手写的 Skill。然后试试这句提示。

> 用 FlowDemo 查一下支持哪些语言，然后用中文问候 Flow。

在 Agent 的调用记录里，你应该能看到两步。

1. `languages` 返回 `["en", "zh"]`。
2. `greet` 收到 `name=Flow` 和 `language=zh`，返回 **你好，Flow！**

[查看手写的 Skill](https://flowllm-ai.github.io/flowllm/zh/guide/skill/) · [配置 Agent 并核对调用记录](https://flowllm-ai.github.io/flowllm/zh/guide/agents/)

## 用不同接口调用同一个 Job

下面四个示例都用中文问候 Flow。CLI、HTTP 和 MCP 共用终端 A 的服务，Python SDK 在当前进程里运行应用。

<details>
<summary>CLI · 在终端 B 指定语言</summary>

```sh
flowdemo greet name=Flow language=zh
```

</details>

<details>
<summary>HTTP · 向 /jobs/greet 发送 JSON</summary>

```sh
curl --json '{"name":"Flow","language":"zh"}' \
  "${FLOWDEMO_URL:-http://127.0.0.1:8080}/jobs/greet"
```

本机默认无需令牌。启用鉴权后，给 `curl` 加上 `-H "Authorization: Bearer $FLOWDEMO_TOKEN"`。

</details>

<details>
<summary>MCP · 用 FastMCP 调用 greet 工具</summary>

```python
import asyncio
import os
from fastmcp import Client

async def main():
    url = os.getenv("FLOWDEMO_URL") or "http://127.0.0.1:8080"
    token = os.getenv("FLOWDEMO_TOKEN") or None
    async with Client(url.rstrip("/") + "/mcp", auth=token) as client:
        result = await client.call_tool("greet", {"name": "Flow", "language": "zh"})
        print(result.structured_content["answer"])

asyncio.run(main())
```

</details>

<details>
<summary>Python SDK · 在自己的程序里调用 FlowDemo</summary>

```python
import asyncio
from flowdemo import FlowDemo

async def main():
    async with FlowDemo() as app:
        result = await app.call("greet", name="Flow", language="zh")
        print(result.answer)

asyncio.run(main())
```

</details>

CLI 直接输出问候语，HTTP 的返回值在 `answer` 字段里，两个 Python 示例直接打印问候语。[查看请求、响应和错误码](https://flowllm-ai.github.io/flowllm/zh/reference/interfaces/)

**结束示例**　回到启动服务的目录，查看状态并停止服务。

```sh
flowdemo daemon status
flowdemo daemon stop
```

## 从示例到自己的应用

以 `greet` 为例。[应用配置](examples/flowdemo/builtin/config/default.yaml)把这个 Job 交给 `GreetStep` 执行。每次请求都会创建一个新的 Step，`Ref(Greeter)` 让它复用应用里的问候组件。

<!-- example tool -->

```python
@register("greet_step")
class GreetStep(BaseStep):
    input_model = GreetRequest
    greeter = Ref(Greeter)

    async def execute(self, ctx):
        return self.greeter.greet(ctx.request.name, ctx.request.language)
```

试着把 [`Greeter.templates`](examples/flowdemo/core/components/greeter.py) 中的中文模板改成 `欢迎你，{name}！`。重新启动服务，在终端 B 运行 `flowdemo greet name=Flow language=zh`，就能看到 **欢迎你，Flow！**。HTTP 和 MCP 调用也会得到新的问候语。

## 运行参考应用

FlowDemo 和 FlowLLM 默认都使用 8080 端口。如果 FlowDemo 仍在运行，请先在启动目录执行 `flowdemo daemon stop`。

在仓库根目录执行 `pip install -e .`。FlowLLM 默认加载 Machine 插件，按需采集指标。主机信息默认仅供内部使用。可在本机运行 `flowllm start jobs.machine.machine_status.expose=true`，再从另一终端执行 `flowllm machine_status 'sections=["cpu","memory"]'`。公开到网络前请设置 `FLOWLLM_TOKEN`。FlowDemo 使用独立的 `FLOWDEMO_TOKEN`。

[从头开发一个应用](https://flowllm-ai.github.io/flowllm/zh/developers/first-app/) · [嵌入已有 Python 项目](https://flowllm-ai.github.io/flowllm/zh/developers/embedding/) · [开发插件](https://flowllm-ai.github.io/flowllm/zh/developers/plugins/)

<details>
<summary>如果需要流式输出、定时运行或长时间计算呢？</summary>

![json 一次返回完整结果，stream 分段返回，interval 间隔运行，cron 按计划执行。](docs/figure/jobs.svg)

- **逐段返回结果**　用[流式 Job](https://flowllm-ai.github.io/flowllm/zh/concepts/jobs/#请求与流式输出)把处理结果分段交给客户端。
- **定时运行**　给已有的 JSON Job [配置固定间隔或 Cron 规则](https://flowllm-ai.github.io/flowllm/zh/concepts/jobs/#为已有-job-配置调度)。
- **长时间计算**　用[独立任务](https://flowllm-ai.github.io/flowllm/zh/concepts/tasks/)运行计算。即使 Worker 重启，也能通过原来的任务 ID 查询进度。

</details>

## 文档

| 栏目 | 阅读入口 |
| --- | --- |
| 快速开始 | [认识 FlowLLM](https://flowllm-ai.github.io/flowllm/zh/start/overview/) · [安装与启动](https://flowllm-ai.github.io/flowllm/zh/start/quickstart/) · [FlowDemo 示例](https://flowllm-ai.github.io/flowllm/zh/start/flowdemo/) · [体验 Web 页面](https://flowllm-ai.github.io/flowllm/zh/start/web/) |
| 工作原理 | [核心架构](https://flowllm-ai.github.io/flowllm/zh/concepts/architecture/) · [Step 与组件](https://flowllm-ai.github.io/flowllm/zh/concepts/steps/) · [Job 与调度](https://flowllm-ai.github.io/flowllm/zh/concepts/jobs/) · [独立任务](https://flowllm-ai.github.io/flowllm/zh/concepts/tasks/) |
| 使用手册 | [编写 Skill](https://flowllm-ai.github.io/flowllm/zh/guide/skill/) · [接入 Agent](https://flowllm-ai.github.io/flowllm/zh/guide/agents/) · [部署与服务管理](https://flowllm-ai.github.io/flowllm/zh/guide/deployment/) · [监控与问题排查](https://flowllm-ai.github.io/flowllm/zh/guide/troubleshooting/) |
| 开发者 | [开发第一个应用](https://flowllm-ai.github.io/flowllm/zh/developers/first-app/) · [嵌入已有应用](https://flowllm-ai.github.io/flowllm/zh/developers/embedding/) · [插件开发](https://flowllm-ai.github.io/flowllm/zh/developers/plugins/) · [开发与贡献](https://flowllm-ai.github.io/flowllm/zh/developers/contributing/) |
| API 参考 | [调用接口](https://flowllm-ai.github.io/flowllm/zh/reference/interfaces/) · [配置参考](https://flowllm-ai.github.io/flowllm/zh/reference/configuration/) · [内置 Job 与参数](https://flowllm-ai.github.io/flowllm/zh/reference/builtin-jobs/) |

## 相关项目

- **[Finance MCP](https://github.com/FlowLLM-AI/finance-mcp)** [基于 `reme.app` 构建](https://github.com/FlowLLM-AI/finance-mcp/blob/main/finance_mcp/core/application.py)，可将财联社快讯和 Binance 现货分钟线下载到本地。
- **[AxonX](https://github.com/FlowLLM-AI/AxonX)** [通过 `reme.app` 启动量化研究任务](https://github.com/FlowLLM-AI/AxonX/blob/main/axonx/core/application.py)，支持在 Studio 中比较回测结果。

## 参与贡献

遇到问题或有新想法，欢迎[提交 Issue](https://github.com/FlowLLM-AI/flowllm/issues/new/choose)。提交代码、示例或文档前，请阅读[贡献指南](https://flowllm-ai.github.io/flowllm/zh/developers/contributing/)。安全问题请[私密报告](https://github.com/FlowLLM-AI/flowllm/security/advisories/new)。

## 许可证

FlowLLM 使用 [Apache License 2.0](LICENSE)。
