<h1 align="center">
  <img src="docs/figure/logo.svg" alt="FlowLLM" width="360">
</h1>

<p align="center">
  <strong>面向 AI Agent 的轻量级 Python 工具开发框架。</strong><br>
  一次开发，通过 CLI、MCP、HTTP 或 Python SDK 调用。
</p>

<p align="center">
  <a href="pyproject.toml"><img src="https://img.shields.io/badge/Python-3.11%2B-2577bd?style=flat-square&amp;logo=python&amp;logoColor=white" alt="Python 3.11+"></a>
  <a href="https://pypi.org/project/flowllm/"><img src="https://img.shields.io/pypi/v/flowllm?style=flat-square&amp;logo=pypi&amp;logoColor=white" alt="PyPI 版本"></a>
  <a href="https://pypi.org/project/flowllm/"><img src="https://img.shields.io/pypi/dm/flowllm?label=&amp;style=flat-square&amp;logo=pypi&amp;logoColor=white" alt="每月下载量"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/-Apache--2.0-2577bd?style=flat-square&amp;logo=apache&amp;logoColor=white" alt="Apache 2.0"></a>
  <a href="skills/flowapp/SKILL.md"><img src="https://img.shields.io/badge/-Agent_Skill-6753d5?style=flat-square&amp;logo=github&amp;logoColor=white" alt="查看生成的 Skill"></a>
  <a href="docs/zh/index.md"><img src="https://img.shields.io/badge/-%E4%B8%AD%E6%96%87%E6%96%87%E6%A1%A3-00877d?style=flat-square&amp;logo=readthedocs&amp;logoColor=white" alt="中文文档"></a>
  <a href="README.md"><img src="https://img.shields.io/badge/-English-df8014?style=flat-square&amp;logo=googletranslate&amp;logoColor=white" alt="English"></a>
</p>

<img src="docs/figure/flowllm-design-animated.svg" width="100%" alt="Agent 按照生成的 SKILL.md，通过四种入口之一调用 demo，传入 Flow，得到 Hello, Flow!">

## 🧠 FlowLLM 是什么？

用 Python 写一个工具，先在终端验证，再把它交给 Agent。FlowLLM 用同一份输入定义校验请求、向 MCP 客户端描述工具，并**自动生成 `SKILL.md`**。参数变化后，重新生成就能更新使用说明。

| 能力 | 适合用来做什么 |
| --- | --- |
| 统一调用 | 让脚本、Agent 和 Python 应用共用一份业务逻辑 |
| 生成 Skill | 从 Job 定义提取工具名、参数和可用入口，按版本补充中英文示例 |
| 组件复用 | 在多次请求间共享客户端和连接，按依赖顺序启动与关闭 |
| 自动调度 | 按需执行、逐步返回结果、后台轮询或定时更新 |
| 独立任务 | 跟踪耗时计算的进度，在 Worker 重启后继续查询同一任务 |

## 🚀 快速开始

在 Linux 或 macOS 上使用 Python 3.11+。进入仓库根目录，在虚拟环境中安装当前源码和 [FlowApp 示例](docs/flowapp/)。运行下面的问候工具无需模型 API Key。

```sh
python -m pip install -e . -e ./docs/flowapp
flowapp start job=demo name=Flow
```

看到 `"success": true` 和 `"answer": "Hello, Flow!"` 就跑通了第一次本地调用。`flowapp` 是示例应用的命令。框架自带的 `flowllm` 命令可用 `flowllm start job=version` 检查版本。

## 🛠️ 开发第一个工具

[示例源码](docs/flowapp/flowapp/__init__.py)把 `name` 定义为必填字符串。每次调用时，`DemoStep` 从请求读取名字，调用共享的问候组件。

```python
class DemoStep(BaseStep):
    input_model = DemoRequest
    greeter = Ref(Greeter)

    async def execute(self):
        ctx = self.context
        ctx.response.answer = self.greeter.greet(ctx.request.name)
```

[配置文件](docs/flowapp/flowapp/default.yaml)把这一步组合成对外开放的 `demo` Job。运行 `flowapp start` 并保持服务开启，在另一个终端或客户端试用。

| 入口 | 调用同一个 `demo` |
| --- | --- |
| CLI | `flowapp demo name=Flow` |
| MCP | 通过 Streamable HTTP 连接 `http://127.0.0.1:8080/mcp`，调用 `demo`，传入 `{"name":"Flow"}` |
| HTTP | `curl --json '{"name":"Flow"}' http://127.0.0.1:8080/demo` |
| Python SDK | 在 `async with FlowApp() as app` 内执行 `await app.call("demo", name="Flow")` |

四种入口的 `answer` 都是 `Hello, Flow!`。SDK 可以直接在进程内运行。调用失败时查看 `metadata.error`。

## 🤖 生成 Skill，接入 Agent

```sh
flowapp build skill language=zh output=skills-zh
```

把生成的 `skills-zh/flowapp/` 文件夹放到 Agent 的技能目录，给它配置 CLI 或 MCP，然后问它 **「请用 FlowApp 问候 Flow」**。在调用记录中确认它传入了 `name=Flow`，并从 `answer` 读到了问候语。

默认英文版用 `flowapp build skill` 生成，可直接查看 [SKILL.md](skills/flowapp/SKILL.md)。生成文件无需启动服务。试用结束后，在同一工作区运行 `flowapp daemon stop`。

## 📚 文档

| 想要完成的事 | 阅读入口 |
| --- | --- |
| 跑通第一个例子 | [快速开始](docs/zh/getting-started/01-quickstart.md) · [开发工具](docs/zh/getting-started/02-first-tool.md) · [生成 Skill](docs/zh/getting-started/03-skill.md) · [接入 Agent](docs/zh/getting-started/04-agent.md) |
| 理解框架、扩展应用 | [架构](docs/zh/architecture.md) · [Step 与组件](docs/zh/guides/01-steps.md) · [Job 与调度](docs/zh/guides/02-jobs.md) · [独立任务](docs/zh/guides/03-tasks.md) |
| 集成到已有项目 | [嵌入应用](docs/zh/guides/04-embedding.md) · [插件开发](docs/zh/guides/05-plugins.md) |
| 查询参数 | [调用接口](docs/zh/reference/01-api.md) · [配置](docs/zh/reference/02-configuration.md) · [内置工具](docs/zh/reference/03-builtin-jobs.md) |
| 管理服务 | [部署与鉴权](docs/zh/operations/01-deployment.md) · [监控与排查](docs/zh/operations/02-observability.md) |

## 🤝 参与贡献

从[开发与贡献](docs/zh/contributing.md)了解源码结构、本地检查、测试与发布流程。全部指南见[中文文档首页](docs/zh/index.md)。

## 📄 许可证

[Apache License 2.0](LICENSE)
