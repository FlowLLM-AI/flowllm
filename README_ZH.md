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

同事想在终端里用你的 Python 函数，网页需要一个 HTTP 接口，Agent 也想把它当作工具。下次增加一个参数，你要改几个地方？

用 **FlowLLM**，你只需定义一次 Job，就能通过 **命令行、HTTP、MCP 和 Python SDK** 调用。输入校验、命令行帮助和 Agent 看到的工具参数，都来自同一份请求模型。

- **写一个应用。** [FlowDemo](https://flowllm-ai.github.io/flowllm/zh/start/flowdemo/) 把双语问候做成了命令、网页表单和 MCP 工具。顺着一次请求往下看，就能找到决定问候语的那行代码。
- **复用一个插件。** [News](https://flowllm-ai.github.io/flowllm/zh/start/news/) 安装一次，两个应用都能用。每个应用自己决定加载哪些插件、公开哪些 Job。

<img src="docs/figure/flowllm-design-animated.svg" width="100%" alt="CLI、HTTP 和 MCP 调用 FlowDemo 服务，SDK 在当前进程运行同一个问候 Job。">

## ✨ 为什么用 FlowLLM？

| 你想做什么 | 在哪里定义 | 能验证什么 |
| --- | --- | --- |
| 复现 Agent 的一次调用 | [请求模型](https://github.com/FlowLLM-AI/flowllm/blob/main/examples/flowdemo/plugins/greeting/schema/greet.py) | 把 Agent 传入的参数原样拿到终端里试 |
| 复用客户端或模型 | 多个 Step 共用的[组件](https://flowllm-ai.github.io/flowllm/zh/concepts/steps/) | 同一 Worker 里的两个 Job 可以使用同一个实例 |
| 控制客户端能看到什么 | 每个 Job 的 `expose` | 默认加载 [Machine](https://flowllm-ai.github.io/flowllm/zh/guide/machine/)，主机指标仍只供内部使用 |
| 在后台执行工作 | [定时调度](https://flowllm-ai.github.io/flowllm/zh/concepts/jobs/)或[托管任务](https://flowllm-ai.github.io/flowllm/zh/concepts/tasks/) | 按时运行 Job，或在 Worker 重启后继续跟踪同一次计算 |

## 📰 最新动态

- **2026 年 12 月** · [Machine、Greeting 和 News 各自独立成包](https://github.com/FlowLLM-AI/flowllm/commit/40707ad2756c7ec3fac8fd3287f49b496ef1686d)。[插件开发指南](https://flowllm-ai.github.io/flowllm/zh/developers/plugins/)介绍了每个应用如何按需选择插件。

## 🚀 快速开始

在 Linux 或 macOS 上准备 Python 3.11+，打开两个使用同一 Python 环境的终端。两个示例都不需要模型或 API Key。

### 1. 安装 FlowLLM

在**终端一**任选一种方式安装。要体验下面的五分钟问候示例，请选择源码安装。

**从 PyPI 安装**

```sh
pip install flowllm
```

**从源码安装**

```sh
git clone https://github.com/FlowLLM-AI/flowllm.git
cd flowllm
pip install -e . -e ./examples
```

两种方式都会安装 `flowllm` 命令和 Machine 插件。源码安装还会提供 `flowdemo` 命令和可选的 News 插件。

也可以用 [Docker Compose](https://flowllm-ai.github.io/flowllm/zh/start/quickstart/#docker) 在本机启动 FlowLLM 参考应用。

### 2. 启动服务

在**终端一**选择一个服务，启动后保持运行。两个服务的默认地址都是 `http://127.0.0.1:8080`。

**FlowLLM（PyPI 或源码）** 启动带有 Machine 插件的参考应用。

```sh
flowllm start
```

**FlowDemo（源码）** 启动双语问候应用。

```sh
flowdemo start
```

### 3. 验证服务

在**终端二**进入启动服务的目录，按刚才选择的应用验证。

**FlowLLM** · 确认 `answer.ready` 为 `true`，再查看版本和公开的 Job。

```sh
flowllm health_check --json
flowllm version
flowllm help
```

默认公开 `health_check`、`version` 和 `help`。服务把 `machine_status` 留在内部。下面用单独的本地进程读取一次内存使用率，结果在 `answer.sections.memory.data.usage_percent` 中。第二条命令停止参考服务。

```sh
flowllm run jobs.machine_status.expose=true machine_status 'sections=["memory"]' --json
flowllm daemon stop
```

**FlowDemo** · 发出一句问候，保持服务运行，继续下面的示例。

```sh
flowdemo greet name=Flow
```

预期看到 **Hello, Flow!** 详见[安装与端口配置](https://flowllm-ai.github.io/flowllm/zh/start/quickstart/)和[交互示例](https://flowllm-ai.github.io/flowllm/zh/#examples)。

### 5 分钟 FlowDemo 示例

**Agent 想用法语问候 Flow，调用失败了。** 你可以用 `flowdemo greet name=Flow language=fr` 复现。在终端二查清允许的输入，再换个客户端验证。

**1. 查看参数说明**

```sh
flowdemo help name=greet
```

在 `parameters.properties.language.enum` 中找到请求模型允许的语言代码。

**2. 查询应用支持的语言，换成中文重试**

```sh
flowdemo languages
```

应用返回 `["en", "zh"]`。选择 `zh` 再试一次。

```sh
flowdemo greet name=Flow language=zh
```

这次请求通过了校验，结果是 **你好，Flow！**

**3. 用另一种方式发送同一组参数**

HTTP 和 MCP 访问正在运行的服务，SDK 在当前 Python 进程里执行 Job。

<details>
<summary>HTTP · 从响应的 answer 字段读取问候语</summary>

```sh
curl --json '{"name":"Flow","language":"zh"}' \
  "${FLOWDEMO_URL:-http://127.0.0.1:8080}/jobs/greet"
```

如果启用了鉴权，给请求加上 `-H "Authorization: Bearer $FLOWDEMO_TOKEN"`。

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
<summary>Python SDK · 在当前进程里调用 Job</summary>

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

## 🔌 接入 Agent

让 Agent 能在终端运行 `flowdemo`，或把它的 MCP 客户端连到 `http://127.0.0.1:8080/mcp`。可以用[示例 Skill](https://flowllm-ai.github.io/flowllm/zh/guide/skill/) 教它先查支持的语言，再发问候。

> 请用 FlowDemo 列出支持的语言，然后用中文问候 Flow。

查看[工具调用记录](https://flowllm-ai.github.io/flowllm/zh/guide/agents/)。应该先看到 `languages`，随后是带有 `name=Flow` 和 `language=zh` 的 `greet`。试完后，在终端二 停止服务。

```sh
flowdemo daemon stop
```

## 🧩 FlowLLM 如何工作？

### 一次请求如何变成一句问候

[问候插件清单](https://github.com/FlowLLM-AI/flowllm/blob/main/examples/flowdemo/plugins/greeting/plugin.yaml)把 `greet` 交给下面的 Step。每次调用时，FlowLLM 校验输入，创建一个新的 `GreetStep`，再由它通过 `Ref` 取到配置的问候组件。

<!-- example tool -->

```python
@register("greet_step")
class GreetStep(BaseStep):
    input_model = GreetRequest
    greeter = Ref(BaseGreeter)

    async def execute(self, ctx: JobContext[GreetRequest]) -> str:
        return self.greeter.greet(ctx.request.name, ctx.request.language)
```

`greet` 和 `languages` 共用 [LocalGreeter](https://github.com/FlowLLM-AI/flowllm/blob/main/examples/flowdemo/plugins/greeting/components/greeter/local.py)。把它的中文模板改成 `欢迎，{name}！`，在刚才安装的源码目录里直接运行 Job。

```sh
flowdemo run greet name=Flow language=zh
```

结果会变成 **欢迎，Flow！** 重新启动 FlowDemo 后，Agent 就能拿到新问候语。要在浏览器中验证，先[设置令牌并启用网页](https://flowllm-ai.github.io/flowllm/zh/start/web/)。

### 两个应用如何共用一个插件

[FlowDemo](https://github.com/FlowLLM-AI/flowllm/blob/main/examples/flowdemo/core/application.py) 继承 `FlowLLMApp`，默认选择 Greeting。FlowLLM 默认选择 Machine。[示例包](https://github.com/FlowLLM-AI/flowllm/blob/main/examples/pyproject.toml)为两个应用都注册了 News。

```sh
flowdemo run 'plugins=["news"]' news_report 'sources=["A","B","A"]'
flowllm run 'plugins=["news"]' news_report 'sources=["A","B","A"]'
```

这两次调用都只选中 News，都返回 `{"A": 2, "B": 1}`。三个来源标签全部来自当前请求，无需访问新闻网站或启动服务。

## 🤝 开发与贡献

| 从哪里开始 | 可以试着做什么 |
| --- | --- |
| [第一个应用](https://flowllm-ai.github.io/flowllm/zh/developers/first-app/) | 继承 `FlowLLMApp`，给应用起名，声明默认配置和命令行入口 |
| [可复用插件](https://flowllm-ai.github.io/flowllm/zh/developers/plugins/) | 把请求、Step、组件和清单打成一个包，再[验证安装结果](https://flowllm-ai.github.io/flowllm/zh/developers/testing/) |
| [已有 Python 应用](https://flowllm-ai.github.io/flowllm/zh/developers/embedding/) | 在宿主应用的生命周期里启动和关闭 FlowLLM |

提交改动前请阅读[贡献指南](https://flowllm-ai.github.io/flowllm/zh/developers/contributing/)。遇到缺陷或有新想法，欢迎[提交问题](https://github.com/FlowLLM-AI/flowllm/issues/new/choose)。安全问题请[私下报告](https://github.com/FlowLLM-AI/flowllm/security/advisories/new)。

## 📚 文档

| 我想做什么 | 阅读入口 |
| --- | --- |
| 跑通示例 | [概览](https://flowllm-ai.github.io/flowllm/zh/start/overview/) · [安装与启动](https://flowllm-ai.github.io/flowllm/zh/start/quickstart/) · [FlowDemo](https://flowllm-ai.github.io/flowllm/zh/start/flowdemo/) · [网页表单](https://flowllm-ai.github.io/flowllm/zh/start/web/) · [News](https://flowllm-ai.github.io/flowllm/zh/start/news/) |
| 理解执行过程 | [架构](https://flowllm-ai.github.io/flowllm/zh/concepts/architecture/) · [Step 与组件](https://flowllm-ai.github.io/flowllm/zh/concepts/steps/) · [Job 与调度](https://flowllm-ai.github.io/flowllm/zh/concepts/jobs/) · [独立任务](https://flowllm-ai.github.io/flowllm/zh/concepts/tasks/) |
| 运行服务 | [接入 Agent](https://flowllm-ai.github.io/flowllm/zh/guide/agents/) · [编写 Skill](https://flowllm-ai.github.io/flowllm/zh/guide/skill/) · [主机指标](https://flowllm-ai.github.io/flowllm/zh/guide/machine/) · [部署](https://flowllm-ai.github.io/flowllm/zh/guide/deployment/) · [排查问题](https://flowllm-ai.github.io/flowllm/zh/guide/troubleshooting/) |
| 查阅接口 | [调用方式](https://flowllm-ai.github.io/flowllm/zh/reference/interfaces/) · [配置参考](https://flowllm-ai.github.io/flowllm/zh/reference/configuration/) · [内置 Job](https://flowllm-ai.github.io/flowllm/zh/reference/builtin-jobs/) |

另外两个直接使用 `reme-app` 的项目也值得参考。[Finance MCP](https://github.com/FlowLLM-AI/finance-mcp) 负责采集和回放金融数据，[AxonX](https://github.com/FlowLLM-AI/AxonX) 负责研究任务和回测。

## 👥 贡献者

感谢每一位[贡献者](https://github.com/FlowLLM-AI/flowllm/graphs/contributors)开发框架、验证示例和维护双语文档。

## ⚖️ 许可证

FlowLLM 使用 [Apache License 2.0](https://github.com/FlowLLM-AI/flowllm/blob/main/LICENSE)。
