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

在 Linux 或 macOS 上用 Python 3.11 及以上版本运行 FlowDemo。

**1. 安装**

```sh
git clone https://github.com/FlowLLM-AI/flowllm.git
cd flowllm
pip install -e . -e ./flowdemo
```

**2. 运行**

```sh
flowdemo start job=greet name=Flow
```

**3. 示例输出** · [完整响应](https://flowllm-ai.github.io/flowllm/docs/zh/reference/01-api/#响应字段)

```json
{
  "success": true,
  "answer": "Hello, Flow!",
  "metadata": { "job": "greet" }
}
```

## 🛠️ 开发第一个应用

[FlowDemo](https://flowllm-ai.github.io/flowllm/zh/flowdemo/) 通过[应用配置](flowdemo/flowdemo/default.yaml)对外提供两个 Job。`languages` 查询支持的语言，`greet` 用指定语言问候用户。它们共用一个 [`Greeter` 组件](flowdemo/flowdemo/greetings.py)。

1. **写组件**。继承 `BaseComponent`，用 `@register("local")` 声明共享的 `Greeter`。
2. **写 Step**。继承 `BaseStep`，用 `@register("greet_step")` 命名，在 `execute()` 中通过 `Ref(Greeter)` 调用组件。
3. **定义应用**。在 `greetings.py` 的 `__all__` 中导出实现。继承 `Application`，用 `AppSpec` 指定配置文件，设置 `modules = (greetings,)`。
4. **组装 Job**。在 `default.yaml` 中创建组件实例，把 `greet_step` 放进 `greet`。运行 `flowdemo start job=greet name=Flow` 验证。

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

**一次开发，通过 CLI、MCP、HTTP 或 Python SDK 调用。**

使用 CLI、MCP 或 HTTP 前，先在另一个终端运行 `flowdemo start`。Python SDK 可在当前进程中直接调用。

| 入口 | 调用同一个 `greet` |
| --- | --- |
| CLI | `flowdemo greet name=Flow` |
| MCP | 通过 Streamable HTTP 连接 `http://127.0.0.1:8080/mcp`，调用 `greet`，传入 `{"name":"Flow"}` |
| HTTP | `curl --json '{"name":"Flow"}' http://127.0.0.1:8080/greet` |
| Python SDK | 在 [`async with FlowDemo() as app`](https://flowllm-ai.github.io/flowllm/docs/zh/reference/01-api/#python-sdk) 中执行 `await app.call("greet", name="Flow")` |

## 🤖 生成 Skill，接入 Agent

```sh
flowdemo build_skill language=zh --output skills/flowdemo/SKILL.md
```

将 `skills/flowdemo/` 放入 Agent 的技能目录。生成的 `SKILL.md` 包含 CLI 命令和对应的 MCP 工具。配置好 CLI 或 MCP 访问权限后，试试这条指令。

> 用 FlowDemo 查一下支持哪些语言，然后用中文问候 Flow。

Agent 可以先调用 `languages`，再用 `name=Flow language=zh` 调用 `greet`，得到 `你好，Flow！`。用 `flowdemo daemon stop` 停止服务。

## 🧩 FlowLLM 应用与相关项目

| GitHub 仓库 | 用途 | 应用实现 |
| --- | --- | --- |
| [Finance MCP](https://github.com/FlowLLM-AI/finance-mcp) | 采集行情和新闻，按版本读取分析时使用的数据。 | [基于 FlowLLM 构建](https://github.com/FlowLLM-AI/finance-mcp/blob/main/finance_mcp/app.py) |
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
