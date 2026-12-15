<h1 align="center">
  <img src="https://raw.githubusercontent.com/flowllm-ai/flowllm/main/docs/figure/logo.svg" alt="FlowLLM" width="360">
</h1>

<p align="center">
  <strong>A lightweight Python framework for building AI agent tools.</strong><br>
  Build once, call via CLI, MCP, HTTP, or the Python SDK.
</p>

<p align="center">
  <a href="https://github.com/flowllm-ai/flowllm/blob/main/pyproject.toml"><img src="https://img.shields.io/badge/Python-3.11%2B-2577bd?style=flat-square&amp;logo=python&amp;logoColor=white" alt="Python 3.11+"></a>
  <a href="https://pypi.org/project/flowllm/"><img src="https://img.shields.io/pypi/v/flowllm?style=flat-square&amp;logo=pypi&amp;logoColor=white" alt="PyPI version"></a>
  <a href="https://pypi.org/project/flowllm/"><img src="https://img.shields.io/pypi/dm/flowllm?label=&amp;style=flat-square&amp;logo=pypi&amp;logoColor=white" alt="Monthly downloads"></a>
  <a href="https://github.com/FlowLLM-AI/flowllm/graphs/commit-activity"><img src="https://img.shields.io/github/commit-activity/m/FlowLLM-AI/flowllm?style=flat-square&amp;logo=github&amp;logoColor=white" alt="GitHub monthly commits"></a>
  <a href="https://github.com/FlowLLM-AI/flowllm/blob/main/docs/en/contributing.md#clone-badge"><img src="https://raw.githubusercontent.com/flowllm-ai/flowllm/main/docs/figure/clones.svg" alt="GitHub clones in the last 14 days"></a>
  <a href="https://github.com/flowllm-ai/flowllm/blob/main/LICENSE"><img src="https://img.shields.io/badge/-Apache--2.0-2577bd?style=flat-square&amp;logo=apache&amp;logoColor=white" alt="Apache 2.0"></a>
  <br>
  <a href="https://github.com/flowllm-ai/flowllm/blob/main/docs/en/getting-started/03-skill.md"><img src="https://img.shields.io/badge/-Agent_Skill-6753d5?style=flat-square&amp;logo=github&amp;logoColor=white" alt="Generate an agent skill"></a>
  <a href="https://github.com/flowllm-ai/flowllm/blob/main/docs/en/index.md"><img src="https://img.shields.io/badge/-Docs-00877d?style=flat-square&amp;logo=readthedocs&amp;logoColor=white" alt="English documentation"></a>
  <a href="https://deepwiki.com/FlowLLM-AI/flowllm"><img src="https://img.shields.io/badge/DeepWiki-Ask_Devin-152E57?style=flat-square&amp;logo=readme&amp;logoColor=white" alt="Ask DeepWiki about FlowLLM"></a>
  <a href="https://github.com/FlowLLM-AI/flowllm/blob/main/README.md"><img src="https://img.shields.io/badge/-English-2577bd?style=flat-square&amp;logo=googletranslate&amp;logoColor=white" alt="English"></a>
  <a href="https://github.com/FlowLLM-AI/flowllm/blob/main/README_ZH.md"><img src="https://img.shields.io/badge/-%E7%AE%80%E4%BD%93%E4%B8%AD%E6%96%87-df8014?style=flat-square&amp;logo=googletranslate&amp;logoColor=white" alt="简体中文"></a>
</p>

<img src="https://raw.githubusercontent.com/flowllm-ai/flowllm/main/docs/figure/flowllm-design-animated.svg" width="100%" alt="An agent follows the generated SKILL.md to call demo with the name Flow through one of four interfaces. Each returns Hello, Flow!">

## 🧠 What is FlowLLM?

Write a Python tool, try it in your terminal, and give an agent the same tool. FlowLLM uses the same input schema to validate requests, describe the tool to MCP clients, and **generate a `SKILL.md` file**. Regenerate the guide when your parameters change.

| Feature | What you can do |
| --- | --- |
| Shared tools | Call the same Python logic from a script, an agent, or an existing application |
| Agent skills | Generate tool names, arguments and available interfaces, with English or Chinese examples for each app version |
| Components | Reuse clients and connections across calls and close them in reverse dependency order |
| Jobs | Handle requests, stream results, run a background loop, or schedule work with cron |
| Tasks | Track a long computation in its own process across worker restarts |

## 🚀 Quickstart

Use Python 3.11+ on Linux or macOS. The [FlowApp example](https://github.com/flowllm-ai/flowllm/tree/main/docs/flowapp) needs no model API key. Already in the repository root? Start with `pip install`.

```sh
git clone https://github.com/FlowLLM-AI/flowllm.git
cd flowllm
pip install -e . -e ./docs/flowapp
flowapp start job=demo name=Flow
```

Look for `"success": true` and `"answer": "Hello, Flow!"`. The two paths install the framework and the `flowapp` example. For the framework alone, run `pip install -e .` and check it with `flowllm start job=version`.

## 🛠️ Build your first tool

The [greeting tool](https://github.com/flowllm-ai/flowllm/blob/main/docs/flowapp/flowapp/__init__.py) reads the name from the request and greets `flowllm` if you leave it out.

```python
class DemoStep(BaseStep):
    async def execute(self):
        name = self.context.arguments.get("name", "flowllm")
        self.context.response.answer = f"Hello, {name}!"
```

The [configuration](https://github.com/flowllm-ai/flowllm/blob/main/docs/flowapp/flowapp/default.yaml) declares `name` as an optional string and exposes this step as `demo`. Run `flowapp start` in one terminal. Use the same directory and Python environment in a second terminal. The first three interfaces below use the running service.

| Interface | Call the same `demo` job |
| --- | --- |
| CLI | `flowapp demo name=Flow` |
| MCP | Connect to `http://127.0.0.1:8080/mcp` over Streamable HTTP. Call `demo` with `{"name":"Flow"}`. |
| HTTP | `curl --json '{"name":"Flow"}' http://127.0.0.1:8080/demo` |
| Python SDK | Import `FlowApp` from `flowapp`. Use `await app.call("demo", name="Flow")` inside `async with FlowApp() as app`. [Full example](https://github.com/flowllm-ai/flowllm/blob/main/docs/en/reference/01-api.md#python-sdk) |

All four return `Hello, Flow!` in `answer`. The SDK runs in your process without a server. On failure, inspect `metadata.error`.

## 🤖 Generate an agent skill

```sh
flowapp build skill
```

FlowApp generates one local file, `skills/flowapp/SKILL.md`, from the [shared template](https://github.com/flowllm-ai/flowllm/blob/main/flowllm/builtin/skill/SKILL.md.tmpl) and its enabled jobs. Use `flowapp build skill language=zh` to regenerate it in Chinese. Generation works without a running service.

Copy `skills/flowapp/` into your agent’s skills directory and give it CLI or MCP access. Ask it to **greet Flow using FlowApp**. Check the tool call for `name=Flow` and the response for `Hello, Flow!`. When finished, run `flowapp daemon stop` from the same workspace.

## 📚 Documentation

Explore the [English guides](https://github.com/flowllm-ai/flowllm/blob/main/docs/en/index.md) or switch to [简体中文](https://github.com/flowllm-ai/flowllm/blob/main/docs/zh/index.md). Both use the same FlowApp example.

| Goal | Guides |
| --- | --- |
| Get started | [Quickstart](https://github.com/flowllm-ai/flowllm/blob/main/docs/en/getting-started/01-quickstart.md) · [First tool](https://github.com/flowllm-ai/flowllm/blob/main/docs/en/getting-started/02-first-tool.md) · [Skills](https://github.com/flowllm-ai/flowllm/blob/main/docs/en/getting-started/03-skill.md) · [Agent setup](https://github.com/flowllm-ai/flowllm/blob/main/docs/en/getting-started/04-agent.md) |
| Build an application | [Architecture](https://github.com/flowllm-ai/flowllm/blob/main/docs/en/architecture.md) · [Steps and components](https://github.com/flowllm-ai/flowllm/blob/main/docs/en/guides/01-steps.md) · [Jobs](https://github.com/flowllm-ai/flowllm/blob/main/docs/en/guides/02-jobs.md) · [Tasks](https://github.com/flowllm-ai/flowllm/blob/main/docs/en/guides/03-tasks.md) |
| Integrate | [Embedding](https://github.com/flowllm-ai/flowllm/blob/main/docs/en/guides/04-embedding.md) · [Plugins](https://github.com/flowllm-ai/flowllm/blob/main/docs/en/guides/05-plugins.md) |
| Look up parameters | [Interfaces](https://github.com/flowllm-ai/flowllm/blob/main/docs/en/reference/01-api.md) · [Configuration](https://github.com/flowllm-ai/flowllm/blob/main/docs/en/reference/02-configuration.md) · [Built-in jobs](https://github.com/flowllm-ai/flowllm/blob/main/docs/en/reference/03-builtin-jobs.md) |
| Run a service | [Deployment and authentication](https://github.com/flowllm-ai/flowllm/blob/main/docs/en/operations/01-deployment.md) · [Monitoring and troubleshooting](https://github.com/flowllm-ai/flowllm/blob/main/docs/en/operations/02-observability.md) |

## 🤝 Contributing

See the [contributor guide](https://github.com/flowllm-ai/flowllm/blob/main/docs/en/contributing.md) for the project layout, local checks, tests, and releases.

## 📄 License

[Apache License 2.0](https://github.com/flowllm-ai/flowllm/blob/main/LICENSE)
