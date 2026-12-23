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

## 🚀 快速开始

在 Linux 或 macOS 上打开两个终端，使用同一个 Python 3.11+ 环境。

**1. 在终端 A 安装 FlowLLM 和示例应用 [FlowDemo](https://flowllm-ai.github.io/flowllm/zh/flowdemo/)**

```sh
git clone https://github.com/FlowLLM-AI/flowllm.git
cd flowllm
pip install -e . -e ./flowdemo
```

**2. 在终端 A 启动服务，保持运行**

```sh
flowdemo start
```

**3. 在终端 B 调用 `greet`**

```sh
flowdemo greet name=Flow
```

✅ 看到 `"answer": "Hello, Flow!"` 就成功了。[更多安装与启动方式](https://flowllm-ai.github.io/flowllm/docs/zh/getting-started/01-quickstart/)

CLI 自动读取最近的 `.env`，终端已导出的值优先。修改文件后，[重启 Worker](https://flowllm-ai.github.io/flowllm/docs/zh/operations/01-deployment/) 即可生效。

## 🔌 四种接入方式

CLI、HTTP 和 MCP 共用终端 A 的服务。在终端 B 里给 CLI 命令加上 `language=zh`，试试中文问候。

```sh
flowdemo greet name=Flow language=zh
```

四种方式都能得到 **你好，Flow！**。CLI 和 HTTP 在 `answer` 中返回问候语，MCP 和 Python SDK 示例直接打印结果。

<details>
<summary>🌐 HTTP · 用 curl 发送 JSON 请求</summary>

开启鉴权时，给 `curl` 加上 `-H "Authorization: Bearer $FLOWLLM_TOKEN"`。

```sh
curl --json '{"name":"Flow","language":"zh"}' \
  "${FLOWLLM_URL:-http://127.0.0.1:8080}/jobs/greet"
```

</details>

<details>
<summary>🔗 MCP · 使用 FastMCP 调用工具</summary>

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

</details>

<details>
<summary>🐍 Python SDK · 在 Python 代码中调用应用</summary>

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

</details>

[交互示例](https://flowllm-ai.github.io/flowllm/zh/#examples) · [接口参考](https://flowllm-ai.github.io/flowllm/docs/zh/reference/01-api/) · [启动与鉴权](https://flowllm-ai.github.io/flowllm/docs/zh/operations/01-deployment/)

## 🤖 生成 Skill，接入 Agent

保持 FlowDemo 运行，在 **终端 B** 生成指南，列出当前身份可用的 CLI 命令和 MCP 工具。

```sh
flowdemo build_skill language=zh --output skills/flowdemo/SKILL.md
```

把 `skills/flowdemo/` 放进 Agent 的技能目录，并配置 CLI 或 MCP 访问权限。然后试试这条指令。

> 用 FlowDemo 查询支持的语言，然后用中文问候 Flow。

**预期调用**　`languages` → `greet` → **你好，Flow！**

[生成 Skill](https://flowllm-ai.github.io/flowllm/docs/zh/getting-started/03-skill/) · [接入 Agent](https://flowllm-ai.github.io/flowllm/docs/zh/getting-started/04-agent/)

<details>
<summary>🛑 查看状态与停止</summary>

在服务启动目录执行。自定义工作区时加上相同的 `workspace.root=…`。

```sh
flowdemo daemon status
flowdemo daemon stop
```

</details>

## 🛠️ 开发第一个应用

[FlowDemo](https://flowllm-ai.github.io/flowllm/zh/flowdemo/) 通过[应用配置](flowdemo/flowdemo/default.yaml)对外提供两个 Job。`languages` 查询支持的语言，`greet` 用指定语言问候用户。它们共用一个 [`Greeter` 组件](flowdemo/flowdemo/greetings.py)。

<!-- example tool -->

```python
@register("greet_step")
class GreetStep(BaseStep):
    input_model = GreetRequest
    output_model = str
    greeter = Ref(Greeter)

    async def execute(self, ctx):
        ctx.response.answer = self.greeter.greet(ctx.request.name, ctx.request.language)
```

<details>
<summary>🧱 用四步组装应用</summary>

1. **写组件**。继承 `BaseComponent`，用 `@register("local")` 声明共享的 `Greeter`。
2. **写 Step**。继承 `BaseStep`，用 `@register("greet_step")` 命名，在 `execute()` 中通过 `Ref(Greeter)` 调用组件。
3. **定义应用**。在 `greetings.py` 的 `__all__` 中导出实现。继承 `Application`，用 `AppSpec` 指定配置文件，设置 `modules = (greetings,)`。
4. **组装 Job**。在 `default.yaml` 中创建组件实例，把 `greet_step` 放进 `greet`。重启服务后用 `flowdemo greet name=Flow` 验证。

</details>

[查看完整代码和配置](https://flowllm-ai.github.io/flowllm/docs/zh/getting-started/02-first-app/)

## ⏱️ 运行与调度

把 Python 步骤组合成 Job，在应用内共享客户端、连接和配置。根据调用场景，选择执行时间和返回结果的方式。

![json 一次返回完整结果，stream 分段返回，interval 间隔运行，cron 按计划执行。](docs/figure/jobs.svg)

耗时计算可以交给[独立任务](https://flowllm-ai.github.io/flowllm/docs/zh/guides/03-tasks/)。即使 Worker 重启，任务进程也会继续运行，仍可用原来的任务 ID 查询进度。

## 🧩 FlowLLM 应用与相关项目

**[Finance MCP](https://github.com/FlowLLM-AI/finance-mcp)** · 下载财联社快讯和 Binance 现货分钟线，保存在本地。 [基于 FlowLLM 构建](https://github.com/FlowLLM-AI/finance-mcp/blob/main/finance_mcp/app.py)

**[AxonX](https://github.com/FlowLLM-AI/AxonX)** · 运行量化研究实验，在 Studio 中比较回测结果。 [AxonX 独立实现](https://github.com/FlowLLM-AI/AxonX/blob/main/axonx/app/core/application.py)

⭐ 如果 FlowLLM 对你有帮助，欢迎在 [GitHub 上点个 Star](https://github.com/FlowLLM-AI/flowllm)。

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


## FlowLLM 0.4.6 部署

用 `flowdemo config check --config app.yaml` 检查配置，用 `flowdemo config explain --role viewer` 查看权限。执行 `flowdemo start service.web.enabled=true service.web.auth.type=anonymous` 可在本机试用内置页面。升级到 0.4.6 时使用新实例，详见[配置参考](https://flowllm-ai.github.io/flowllm/docs/zh/reference/02-configuration/)。
