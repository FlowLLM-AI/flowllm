> FlowLLM 的核心代码已合入 [ReMe 仓库](https://github.com/agentscope-ai/ReMe/tree/main/app)，与 ReMe 一起持续打磨。

<h1 align="center">
  <a href="https://flowllm-ai.github.io/flowllm/zh/"><img src="docs/figure/logo.svg" alt="FlowLLM" width="440"></a>
</h1>

<p align="center">
  <strong>面向 AI Agent 的轻量级 Python 应用开发框架。</strong>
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

## 💡 FlowLLM 是什么？

写好一个 Python 函数，怎样让人能在终端调用，让应用能用 HTTP 调用，也让 Agent 能把它当作工具？

**FlowLLM** 是一个 Python 应用框架。定义一次 Job，就可以通过 CLI、HTTP、MCP 或 Python 调用。自带的 Machine 插件展示了如何采集主机指标，以及如何控制哪些 Job 对外开放。仓库里还有一个更小的应用 **FlowDemo**，你可以从一句 `Hello, Flow!` 追到处理请求的 Python 代码，改完马上验证。

<img src="docs/figure/flowllm-design-animated.svg" width="100%" alt="CLI、HTTP 和 MCP 调用 FlowDemo 服务，SDK 在当前进程运行同一个问候 Job。">

## ✨ 为什么用 FlowLLM？

| 想做什么 | 可以怎样验证 |
| --- | --- |
| 在终端复现 Agent 的调用 | 用同样的名字和语言从 CLI、HTTP、MCP 调用 `greet`。Python SDK 也能在进程内运行这个 Job。 |
| 改一处逻辑，让所有客户端生效 | 修改 FlowDemo 的问候模板并重启，分别从终端和 Agent 查看新文案。 |
| 在不同应用中复用插件 | 给两个应用加载同一个 [News](https://flowllm-ai.github.io/flowllm/zh/start/news/) 插件，统计同一组三条消息的来源。 |
| 控制哪些能力对外开放 | FlowLLM 启动时加载 [Machine](https://flowllm-ai.github.io/flowllm/zh/guide/machine/)，默认只允许内部调用 `machine_status`。 |

## 🚀 快速开始

在 Linux 或 macOS 上打开两个终端，使用同一个 Python 3.11+ 环境。两个示例都无需模型或 API 密钥。想先看看参考服务，选 **PyPI**。想运行并修改问候示例，选**源码安装**。

### 从 PyPI 安装 FlowLLM

**终端 A · 安装并启动**自带 Machine 插件的参考服务，保持运行。

```sh
pip install flowllm
flowllm start
```

**终端 B · 验证服务。** 进入相同目录，服务默认监听 `http://127.0.0.1:8080`。

```sh
flowllm health_check --json
flowllm version
flowllm help
```

先确认 `answer.ready` 为 `true`，再核对版本和公开 Job 列表。默认开放 `health_check`、`version` 和 `help`，主机指标仍为内部可用。

在终端 B 停止服务，释放 8080 端口。

```sh
flowllm daemon stop
```

要查看主机资源，参见[查询主机指标](https://flowllm-ai.github.io/flowllm/zh/guide/machine/)。

### 从源码安装并体验 FlowDemo

**终端 A · 从仓库安装两个项目。** 在独立环境里同时安装 FlowLLM（`.`）和示例项目（`./examples`）。后者提供 `flowdemo` 命令和可选的 News 插件。

```sh
git clone https://github.com/FlowLLM-AI/flowllm.git
cd flowllm
pip install -e . -e ./examples
```

**终端 A · 启动 FlowDemo**

```sh
flowdemo start
```

保持终端 A 运行。服务默认监听 `http://127.0.0.1:8080`。在刚克隆的 `flowllm/` 目录里打开终端 B，让两个终端使用同一工作区。

**终端 B · 发出第一次请求**

```sh
flowdemo greet name=Flow
```

CLI 输出 **Hello, Flow!**。保持终端 A 运行，在终端 B 切换语言并查看完整响应。

```sh
flowdemo languages
flowdemo greet name=Flow language=zh --json
```

第一条命令列出 `["en", "zh"]`。第二次响应里，`answer` 变成了 `你好，Flow！`，`metadata.job` 仍是 `greet`。改变输入就能切换语言。

[安装选项与端口设置](https://flowllm-ai.github.io/flowllm/zh/start/quickstart/) · [在浏览器里试试](https://flowllm-ai.github.io/flowllm/zh/start/web/) · [查看交互示例](https://flowllm-ai.github.io/flowllm/zh/#examples)

## 🔌 让 Agent 使用 FlowDemo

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

## 🧩 一句问候是怎么生成的？

以 `greet` 为例。[问候插件清单](examples/flowdemo/plugins/greeting/plugin.yaml)把这个 Job 交给 `GreetStep` 执行。每次请求都会创建一个新的 Step，`Ref(BaseGreeter)` 让它复用应用里的问候组件。

<!-- example tool -->

```python
@register("greet_step")
class GreetStep(BaseStep):
    input_model = GreetRequest
    greeter = Ref(BaseGreeter)

    async def execute(self, ctx: JobContext[GreetRequest]) -> str:
        return self.greeter.greet(ctx.request.name, ctx.request.language)
```

试着把 [`LocalGreeter.templates`](examples/flowdemo/plugins/greeting/components/greeter/local.py) 中的中文模板改成 `欢迎你，{name}！`。重新启动服务，在终端 B 运行 `flowdemo greet name=Flow language=zh`，就能看到 **欢迎你，Flow！**。HTTP 和 MCP 调用也会得到新的问候语。 切换应用前，用 `flowdemo daemon stop` 停止服务。

## 在参考应用中复用 News

这一步使用上面的源码安装环境。先停止 FlowDemo，释放 8080 端口。在终端 A 启动 FlowLLM，保留默认的 Machine 插件并启用 News。

```sh
flowllm start 'plugins=["machine","news"]'
```

在终端 B 统计三条消息的来源。数据都在请求里，示例不会联网抓取新闻。

```sh
flowllm news_report 'sources=["A","B","A"]'
flowllm daemon stop
```

预期结果是 `{"A": 2, "B": 1}`。News 由前面安装的示例包提供。可以继续[在两个应用里验证 News](https://flowllm-ai.github.io/flowllm/zh/start/news/)，或[查看主机指标](https://flowllm-ai.github.io/flowllm/zh/guide/machine/)。Machine 虽然已加载，仍要显式开放 `machine_status` 才能从客户端查询主机指标。

新应用直接继承 `FlowLLMApp`。用 `app_name` 指定应用名，用 `defaults` 选择默认配置。FlowDemo 用自己的配置加载问候功能，默认不加载 Machine。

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
| 快速开始 | [认识 FlowLLM](https://flowllm-ai.github.io/flowllm/zh/start/overview/) · [安装与启动](https://flowllm-ai.github.io/flowllm/zh/start/quickstart/) · [FlowDemo 示例](https://flowllm-ai.github.io/flowllm/zh/start/flowdemo/) · [体验 Web 页面](https://flowllm-ai.github.io/flowllm/zh/start/web/) · [统计来源](https://flowllm-ai.github.io/flowllm/zh/start/news/) |
| 工作原理 | [核心架构](https://flowllm-ai.github.io/flowllm/zh/concepts/architecture/) · [Step 与组件](https://flowllm-ai.github.io/flowllm/zh/concepts/steps/) · [Job 与调度](https://flowllm-ai.github.io/flowllm/zh/concepts/jobs/) · [独立任务](https://flowllm-ai.github.io/flowllm/zh/concepts/tasks/) |
| 使用手册 | [编写 Skill](https://flowllm-ai.github.io/flowllm/zh/guide/skill/) · [接入 Agent](https://flowllm-ai.github.io/flowllm/zh/guide/agents/) · [部署与服务管理](https://flowllm-ai.github.io/flowllm/zh/guide/deployment/) · [监控与问题排查](https://flowllm-ai.github.io/flowllm/zh/guide/troubleshooting/) · [主机指标](https://flowllm-ai.github.io/flowllm/zh/guide/machine/) |
| 开发者 | [开发第一个应用](https://flowllm-ai.github.io/flowllm/zh/developers/first-app/) · [嵌入已有应用](https://flowllm-ai.github.io/flowllm/zh/developers/embedding/) · [插件开发](https://flowllm-ai.github.io/flowllm/zh/developers/plugins/) · [开发与贡献](https://flowllm-ai.github.io/flowllm/zh/developers/contributing/) · [验证插件](https://flowllm-ai.github.io/flowllm/zh/developers/testing/) |
| API 参考 | [调用接口](https://flowllm-ai.github.io/flowllm/zh/reference/interfaces/) · [配置参考](https://flowllm-ai.github.io/flowllm/zh/reference/configuration/) · [内置 Job 与参数](https://flowllm-ai.github.io/flowllm/zh/reference/builtin-jobs/) |

## 相关项目

- **[Finance MCP](https://github.com/FlowLLM-AI/finance-mcp)** 的[应用入口](https://github.com/FlowLLM-AI/finance-mcp/blob/main/finance_mcp/core/application.py)加载金融插件，可将财联社快讯和 Binance 现货分钟线下载到本地。
- **[AxonX](https://github.com/FlowLLM-AI/AxonX)** [启动量化研究任务](https://github.com/FlowLLM-AI/AxonX/blob/main/axonx/core/application.py)，支持在 Studio 中比较回测结果。

## 参与贡献

遇到问题或有新想法，欢迎[提交 Issue](https://github.com/FlowLLM-AI/flowllm/issues/new/choose)。提交代码、示例或文档前，请阅读[贡献指南](https://flowllm-ai.github.io/flowllm/zh/developers/contributing/)。安全问题请[私密报告](https://github.com/FlowLLM-AI/flowllm/security/advisories/new)。

## 许可证

FlowLLM 使用 [Apache License 2.0](LICENSE)。
