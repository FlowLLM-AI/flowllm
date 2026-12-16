<h1 align="center">
  <a href="https://flowllm-ai.github.io/flowllm/"><img src="https://raw.githubusercontent.com/flowllm-ai/flowllm/main/docs/figure/logo.svg" alt="FlowLLM" width="440"></a>
</h1>

<p align="center">
  <strong>A lightweight Python framework for building agent-ready applications.</strong>
</p>

<p align="center">
  <a href="https://flowllm-ai.github.io/flowllm/docs/en/getting-started/01-quickstart/"><img src="https://img.shields.io/badge/Python-3.11%2B-2577bd?style=flat-square&amp;logo=python&amp;logoColor=white" alt="Python 3.11+"></a>
  <a href="https://pypi.org/project/flowllm/"><img src="https://img.shields.io/pypi/v/flowllm?style=flat-square&amp;logo=pypi&amp;logoColor=white" alt="PyPI version"></a>
  <a href="https://pypi.org/project/flowllm/"><img src="https://img.shields.io/pypi/dm/flowllm?label=&amp;style=flat-square&amp;logo=pypi&amp;logoColor=white" alt="Monthly downloads"></a>
  <a href="https://github.com/FlowLLM-AI/flowllm/graphs/commit-activity"><img src="https://img.shields.io/github/commit-activity/m/FlowLLM-AI/flowllm?style=flat-square&amp;logo=github&amp;logoColor=white" alt="GitHub monthly commits"></a>
  <a href="https://flowllm-ai.github.io/flowllm/contributing/#clone-badge"><img src="https://raw.githubusercontent.com/flowllm-ai/flowllm/main/docs/figure/clones.svg" alt="GitHub clones in the last 14 days"></a>
  <a href="https://github.com/flowllm-ai/flowllm/blob/main/LICENSE"><img src="https://img.shields.io/badge/-Apache--2.0-2577bd?style=flat-square&amp;logo=apache&amp;logoColor=white" alt="Apache 2.0"></a>
  <br>
  <a href="https://flowllm-ai.github.io/flowllm/docs/en/getting-started/03-skill/"><img src="https://img.shields.io/badge/-Agent_Skill-6753d5?style=flat-square&amp;logo=github&amp;logoColor=white" alt="Generate an agent skill"></a>
  <a href="https://flowllm-ai.github.io/flowllm/docs/en/"><img src="https://img.shields.io/badge/-Docs-00877d?style=flat-square&amp;logo=readthedocs&amp;logoColor=white" alt="English documentation"></a>
  <a href="https://deepwiki.com/FlowLLM-AI/flowllm"><img src="https://img.shields.io/badge/DeepWiki-Ask_Devin-152E57?style=flat-square&amp;logo=readme&amp;logoColor=white" alt="Ask DeepWiki about FlowLLM"></a>
  <a href="https://flowllm-ai.github.io/flowllm/readme/"><img src="https://img.shields.io/badge/-English-2577bd?style=flat-square&amp;logo=googletranslate&amp;logoColor=white" alt="English"></a>
  <a href="https://flowllm-ai.github.io/flowllm/zh/readme/"><img src="https://img.shields.io/badge/-%E7%AE%80%E4%BD%93%E4%B8%AD%E6%96%87-df8014?style=flat-square&amp;logo=googletranslate&amp;logoColor=white" alt="简体中文"></a>
</p>

## 🧠 What is FlowLLM?

FlowLLM helps you build and run Python applications that AI agents can use. Implement each capability once, expose it through CLI, MCP, HTTP, or the Python SDK, and generate **`SKILL.md`** with one command to show agents how to use your app.

<img src="https://raw.githubusercontent.com/flowllm-ai/flowllm/main/docs/figure/flowllm-design-animated.svg" width="100%" alt="FlowDemo exposes one greeting through CLI, MCP, HTTP and the Python SDK. Its generated SKILL.md guides the agent.">

| Capability | What you can do |
| --- | --- |
| Application development | Combine Python steps into jobs that share clients, connections, and configuration |
| [Four interfaces](https://flowllm-ai.github.io/flowllm/#examples) | Call the same job from an agent, a shell, or another application |
| Agent skills | Generate one guide per application with command examples, arguments, and MCP tools |
| Scheduling | Respond to requests, stream results, run background loops, or schedule jobs with cron |
| Independent tasks | Track long-running work across service worker restarts |

## 🚀 Quickstart

Try FlowDemo locally with Python 3.11+ on Linux or macOS.

**1. Install**

```sh
git clone https://github.com/FlowLLM-AI/flowllm.git
cd flowllm
pip install -e . -e ./flowdemo
```

**2. Run**

```sh
flowdemo start job=greet name=Flow
```

**3. Sample output** · [Full response](https://flowllm-ai.github.io/flowllm/docs/en/reference/01-api/#response-fields)

```json
{
  "success": true,
  "answer": "Hello, Flow!",
  "metadata": { "job": "greet" }
}
```

## 🛠️ Build your first app

[FlowDemo](https://flowllm-ai.github.io/flowllm/flowdemo/) exposes [two jobs](https://github.com/flowllm-ai/flowllm/blob/main/flowdemo/flowdemo/default.yaml). `languages` lists the supported language codes and `greet` uses one to greet a person. Both share the same [`Greeter` component](https://github.com/flowllm-ai/flowllm/blob/main/flowdemo/flowdemo/greetings.py).

1. **Write a component.** Extend `BaseComponent` and declare the shared `Greeter` with `@register("local")`.
2. **Write a step.** Extend `BaseStep`, name it with `@register("greet_step")`, and use `Ref(Greeter)` to call the component in `execute()`.
3. **Define the app.** Export the classes in `greetings.py` through `__all__`. Extend `Application`, point `AppSpec` at the configuration file, and set `modules = (greetings,)`.
4. **Assemble a job.** In `default.yaml`, configure the component instance and add `greet_step` to `greet`. Try it with `flowdemo start job=greet name=Flow`.

[See the complete code and configuration](https://flowllm-ai.github.io/flowllm/docs/en/getting-started/02-first-app/)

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

**Build once. Call via CLI, MCP, HTTP, or the Python SDK.**

For CLI, MCP, and HTTP, run `flowdemo start` in a separate terminal. The Python SDK runs in the same process as your code.

| Interface | Call the same `greet` job |
| --- | --- |
| CLI | `flowdemo greet name=Flow` |
| MCP | Connect to `http://127.0.0.1:8080/mcp` over Streamable HTTP. Call `greet` with `{"name":"Flow"}`. |
| HTTP | `curl --json '{"name":"Flow"}' http://127.0.0.1:8080/greet` |
| Python SDK | `await app.call("greet", name="Flow")` inside [`async with FlowDemo() as app`](https://flowllm-ai.github.io/flowllm/docs/en/reference/01-api/#python-sdk) |

## 🤖 Generate an agent skill

```sh
flowdemo build_skill --output skills/flowdemo/SKILL.md
```

Copy `skills/flowdemo/` to your agent’s skills directory. The generated `SKILL.md` includes the CLI commands and their MCP equivalents. Give the agent CLI or MCP access and try this request.

> Use FlowDemo to list the supported languages, then greet Flow in Chinese.

The agent can call `languages`, then `greet` with `name=Flow language=zh` to get `你好，Flow！`. Stop the service with `flowdemo daemon stop`.

## 🧩 FlowLLM apps and related projects

| GitHub repository | What you can do | Application code |
| --- | --- | --- |
| [Finance MCP](https://github.com/FlowLLM-AI/finance-mcp) | Collect market data and news, then retrieve the version used in an analysis. | [Built with FlowLLM](https://github.com/FlowLLM-AI/finance-mcp/blob/main/finance_mcp/app.py) |
| [AxonX](https://github.com/FlowLLM-AI/AxonX) | Run quantitative research experiments and compare backtest results in Studio. | [AxonX runtime](https://github.com/FlowLLM-AI/AxonX/blob/main/axonx/app/core/application.py) |

## 📚 Documentation

| Goal | Guides |
| --- | --- |
| Get started | [Quickstart](https://flowllm-ai.github.io/flowllm/docs/en/getting-started/01-quickstart/) · [First app](https://flowllm-ai.github.io/flowllm/docs/en/getting-started/02-first-app/) · [Skills](https://flowllm-ai.github.io/flowllm/docs/en/getting-started/03-skill/) · [Agent setup](https://flowllm-ai.github.io/flowllm/docs/en/getting-started/04-agent/) |
| Build an application | [Architecture](https://flowllm-ai.github.io/flowllm/docs/en/architecture/) · [Steps and components](https://flowllm-ai.github.io/flowllm/docs/en/guides/01-steps/) · [Jobs](https://flowllm-ai.github.io/flowllm/docs/en/guides/02-jobs/) · [Tasks](https://flowllm-ai.github.io/flowllm/docs/en/guides/03-tasks/) |
| Integrate | [Embedding](https://flowllm-ai.github.io/flowllm/docs/en/guides/04-embedding/) · [Plugins](https://flowllm-ai.github.io/flowllm/docs/en/guides/05-plugins/) |
| Look up parameters | [Interfaces](https://flowllm-ai.github.io/flowllm/docs/en/reference/01-api/) · [Configuration](https://flowllm-ai.github.io/flowllm/docs/en/reference/02-configuration/) · [Built-in jobs](https://flowllm-ai.github.io/flowllm/docs/en/reference/03-builtin-jobs/) |
| Run a service | [Deployment and authentication](https://flowllm-ai.github.io/flowllm/docs/en/operations/01-deployment/) · [Monitoring and troubleshooting](https://flowllm-ai.github.io/flowllm/docs/en/operations/02-observability/) |

## 🤝 Contributing

[Open an issue](https://github.com/FlowLLM-AI/flowllm/issues/new/choose) for bugs, feature requests or questions. For code, examples and documentation, see the [contributing guide](https://flowllm-ai.github.io/flowllm/contributing/). [Report security issues privately](https://github.com/FlowLLM-AI/flowllm/security/advisories/new).

## 📄 License

You can use, modify, and distribute FlowLLM under the terms of the [Apache License 2.0](https://github.com/flowllm-ai/flowllm/blob/main/LICENSE).
