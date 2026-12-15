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
  <a href="https://github.com/FlowLLM-AI/flowllm/graphs/commit-activity"><img src="https://img.shields.io/github/commit-activity/m/FlowLLM-AI/flowllm?style=flat-square&amp;logo=github&amp;logoColor=white" alt="GitHub 每月提交量"></a>
  <a href="docs/zh/contributing.md#克隆量徽章"><img src="./docs/figure/clones.svg" alt="GitHub 近 14 天克隆量"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/-Apache--2.0-2577bd?style=flat-square&amp;logo=apache&amp;logoColor=white" alt="Apache 2.0"></a>
  <br>
  <a href="docs/zh/getting-started/03-skill.md"><img src="https://img.shields.io/badge/-Agent_Skill-6753d5?style=flat-square&amp;logo=github&amp;logoColor=white" alt="生成 Agent Skill"></a>
  <a href="docs/zh/index.md"><img src="https://img.shields.io/badge/-%E4%B8%AD%E6%96%87%E6%96%87%E6%A1%A3-00877d?style=flat-square&amp;logo=readthedocs&amp;logoColor=white" alt="中文文档"></a>
  <a href="https://deepwiki.com/FlowLLM-AI/flowllm"><img src="https://img.shields.io/badge/DeepWiki-Ask_Devin-152E57?style=flat-square&amp;logo=readme&amp;logoColor=white" alt="在 DeepWiki 了解 FlowLLM"></a>
  <a href="README.md"><img src="https://img.shields.io/badge/-English-2577bd?style=flat-square&amp;logo=googletranslate&amp;logoColor=white" alt="English"></a>
  <a href="README_ZH.md"><img src="https://img.shields.io/badge/-%E7%AE%80%E4%BD%93%E4%B8%AD%E6%96%87-df8014?style=flat-square&amp;logo=googletranslate&amp;logoColor=white" alt="简体中文"></a>
</p>

## 🧠 FlowLLM 是什么？

FlowLLM 用同一份参数定义校验工具调用、向 MCP 客户端描述工具，并为 Agent 生成 **`SKILL.md`**。

<img src="docs/figure/flowllm-design-animated.svg" width="100%" alt="Agent 按照生成的 SKILL.md，通过四种入口之一调用 demo，传入 Flow，得到 Hello, Flow!">

| 能力 | 适合用来做什么 |
| --- | --- |
| 统一调用 | 让脚本、Agent 和 Python 应用共用一份业务逻辑 |
| 生成 Skill | 从 Job 定义提取工具名、参数和可用入口，按版本补充中英文示例 |
| 组件复用 | 在多次请求间共享客户端和连接，按依赖顺序启动，按相反顺序关闭 |
| 自动调度 | 按需执行、逐步返回结果、后台轮询或定时更新 |
| 独立任务 | 跟踪耗时计算的进度，在 Worker 重启后继续查询同一任务 |

## 🚀 快速开始

```sh
git clone https://github.com/FlowLLM-AI/flowllm.git
cd flowllm
pip install -e . -e ./docs/flowapp
```

```sh
flowapp start job=demo name=Flow
```

```json
{
  "success": true,
  "answer": "Hello, Flow!",
  "metadata": {
    "job": "demo",
    "worker_id": "ab4cda5df9764129acfa1d0b12f70cfa",
    "execution_id": "9433cacb913c42cb9ba688af8626992b",
    "request_id": "45135da637db4e18bbcc243619f69d95",
    "phase": "call",
    "duration_ms": 0.059
  }
}
```

## 🛠️ 开发第一个工具

[FlowApp](docs/flowapp/) 用 [`DemoStep`](docs/flowapp/flowapp/__init__.py) 实现 `demo`。

```python
class DemoStep(BaseStep):
    async def execute(self):
        name = self.context.arguments.get("name", "flowllm")
        self.context.response.answer = f"Hello, {name}!"
```

[`default.yaml`](docs/flowapp/flowapp/default.yaml) 将 `demo` 发布为工具，参数 `name` 为可选字符串。CLI、MCP 和 HTTP 需要先运行 `flowapp start`，Python SDK 可直接在进程内调用。

| 入口 | 调用同一个 `demo` |
| --- | --- |
| CLI | `flowapp demo name=Flow` |
| MCP | 通过 Streamable HTTP 连接 `http://127.0.0.1:8080/mcp`，调用 `demo`，传入 `{"name":"Flow"}` |
| HTTP | `curl --json '{"name":"Flow"}' http://127.0.0.1:8080/demo` |
| Python SDK | 在 [`async with FlowApp() as app`](docs/zh/reference/01-api.md#python-sdk) 中执行 `await app.call("demo", name="Flow")` |

## 🤖 生成 Skill，接入 Agent

```sh
flowapp build skill language=zh
```

根据[模板](flowllm/builtin/skill/SKILL.md.tmpl)和 Job 定义生成 `skills/flowapp/SKILL.md`。省略 `language=zh` 生成英文版。

将 `skills/flowapp/` 放入 Agent 的技能目录，配置 CLI 或 MCP 访问权限，然后让它**用 FlowApp 问候 Flow**。

用 `flowapp daemon stop` 停止服务。

## 📚 文档

[中文文档](docs/zh/index.md) · [English](docs/en/index.md)

| 想要完成的事 | 阅读入口 |
| --- | --- |
| 跑通第一个例子 | [快速开始](docs/zh/getting-started/01-quickstart.md) · [开发工具](docs/zh/getting-started/02-first-tool.md) · [生成 Skill](docs/zh/getting-started/03-skill.md) · [接入 Agent](docs/zh/getting-started/04-agent.md) |
| 理解框架、扩展应用 | [架构](docs/zh/architecture.md) · [Step 与组件](docs/zh/guides/01-steps.md) · [Job 与调度](docs/zh/guides/02-jobs.md) · [独立任务](docs/zh/guides/03-tasks.md) |
| 集成到已有项目 | [嵌入应用](docs/zh/guides/04-embedding.md) · [插件开发](docs/zh/guides/05-plugins.md) |
| 查询参数 | [调用接口](docs/zh/reference/01-api.md) · [配置](docs/zh/reference/02-configuration.md) · [内置工具](docs/zh/reference/03-builtin-jobs.md) |
| 管理服务 | [部署与鉴权](docs/zh/operations/01-deployment.md) · [监控与排查](docs/zh/operations/02-observability.md) |

## 🤝 参与贡献

[开发与贡献](docs/zh/contributing.md)

## 📄 许可证

[Apache License 2.0](LICENSE)
