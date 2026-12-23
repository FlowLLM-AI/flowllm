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

## 🚀 Quickstart

Open two terminals on Linux or macOS. Use the same Python 3.11+ environment in both.

**1. Install FlowLLM and [FlowDemo](https://flowllm-ai.github.io/flowllm/flowdemo/) in terminal A**

```sh
git clone https://github.com/FlowLLM-AI/flowllm.git
cd flowllm
pip install -e . -e ./flowdemo
```

**2. Start the service in terminal A** and leave it running.

```sh
flowdemo start
```

**3. Call `greet` in terminal B**

```sh
flowdemo greet name=Flow
```

✅ Look for `"answer": "Hello, Flow!"` in the response. [More startup options](https://flowllm-ai.github.io/flowllm/docs/en/getting-started/01-quickstart/)

The FlowLLM CLI loads the nearest `.env` for CLI commands. Shell values win. After editing the file, [restart the worker](https://flowllm-ai.github.io/flowllm/docs/en/operations/01-deployment/) to pick up changes.

## 🔌 Four ways to call the app

CLI, HTTP and MCP share the service in terminal A. Try the CLI in terminal B with `language=en`.

```sh
flowdemo greet name=Flow language=en
```

All four examples return `Hello, Flow!` in the `answer` field. The MCP and Python SDK examples print the greeting directly.

<details>
<summary>🌐 HTTP · Send a JSON request with curl</summary>

If authentication is enabled, add `-H "Authorization: Bearer $FLOWLLM_TOKEN"` to `curl`.

```sh
curl --json '{"name":"Flow","language":"en"}' \
  "${FLOWLLM_URL:-http://127.0.0.1:8080}/jobs/greet"
```

</details>

<details>
<summary>🔗 MCP · Call the tool with FastMCP</summary>

Call `greet` over Streamable HTTP. In an existing MCP client, pass `{"name":"Flow","language":"en"}` as the tool arguments.

```python
import asyncio
import os
from fastmcp import Client

async def main():
    url = os.getenv("FLOWLLM_URL") or "http://127.0.0.1:8080"
    token = os.getenv("FLOWLLM_TOKEN") or None
    async with Client(url.rstrip("/") + "/mcp", auth=token) as client:
        result = await client.call_tool("greet", {"name": "Flow", "language": "en"})
        print(result.structured_content["answer"])

asyncio.run(main())
```

</details>

<details>
<summary>🐍 Python SDK · Call the app from Python</summary>

Call the app in process without a server or token.

```python
import asyncio
from flowdemo import FlowDemo

async def main():
    async with FlowDemo() as app:
        result = await app.call("greet", name="Flow", language="en")
        print(result.answer)

asyncio.run(main())
```

</details>

[Interactive examples](https://flowllm-ai.github.io/flowllm/#examples) · [API reference](https://flowllm-ai.github.io/flowllm/docs/en/reference/01-api/) · [Startup and authentication](https://flowllm-ai.github.io/flowllm/docs/en/operations/01-deployment/)

## 🤖 Generate an agent skill

With FlowDemo running, use **terminal B** to generate a guide for the CLI commands and MCP tools available to you.

```sh
flowdemo build_skill language=en --output skills/flowdemo/SKILL.md
```

Copy `skills/flowdemo/` to your agent’s skills directory, give it CLI or MCP access, and try this prompt.

> Use FlowDemo to list supported languages, then greet Flow in English.

**Expected sequence** `languages` → `greet` → `Hello, Flow!`

[Generate a skill](https://flowllm-ai.github.io/flowllm/docs/en/getting-started/03-skill/) · [Connect an agent](https://flowllm-ai.github.io/flowllm/docs/en/getting-started/04-agent/)

<details>
<summary>🛑 Check status and stop</summary>

Run these from the service launch directory. Repeat `workspace.root=…` if you changed the workspace.

```sh
flowdemo daemon status
flowdemo daemon stop
```

</details>

## 🛠️ Build your first app

[FlowDemo](https://flowllm-ai.github.io/flowllm/flowdemo/) exposes [two jobs](https://github.com/flowllm-ai/flowllm/blob/main/flowdemo/flowdemo/default.yaml). `languages` lists the supported language codes and `greet` uses one to greet a person. Both share the same [`Greeter` component](https://github.com/flowllm-ai/flowllm/blob/main/flowdemo/flowdemo/greetings.py).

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
<summary>🧱 Assemble the app in four steps</summary>

1. **Write a component.** Extend `BaseComponent` and declare the shared `Greeter` with `@register("local")`.
2. **Write a step.** Extend `BaseStep`, name it with `@register("greet_step")`, and use `Ref(Greeter)` to call the component in `execute()`.
3. **Define the app.** Export the classes in `greetings.py` through `__all__`. Extend `Application`, point `AppSpec` at the configuration file, and set `modules = (greetings,)`.
4. **Assemble a job.** In `default.yaml`, configure the component instance and add `greet_step` to `greet`. Restart the service and try `flowdemo greet name=Flow`.

</details>

[See the complete code and configuration](https://flowllm-ai.github.io/flowllm/docs/en/getting-started/02-first-app/)

## ⏱️ Jobs and long-running tasks

Combine Python steps into jobs that share clients, connections and configuration. Choose when each job runs and how it returns results.

![A JSON job returns one answer, a stream sends chunks, an interval repeats after a delay and cron runs on a schedule.](https://raw.githubusercontent.com/flowllm-ai/flowllm/main/docs/figure/jobs.svg)

For long computations, use an [independent task](https://flowllm-ai.github.io/flowllm/docs/en/guides/03-tasks/). Its process keeps running across worker restarts, so you can track progress with the same task ID.

## 🧩 FlowLLM apps and related projects

**[Finance MCP](https://github.com/FlowLLM-AI/finance-mcp)** · Download CLS news and Binance spot candles to local files. [Built with FlowLLM](https://github.com/FlowLLM-AI/finance-mcp/blob/main/finance_mcp/app.py)

**[AxonX](https://github.com/FlowLLM-AI/AxonX)** · Run quantitative research experiments and compare backtest results in Studio. [AxonX runtime](https://github.com/FlowLLM-AI/AxonX/blob/main/axonx/app/core/application.py)

⭐ If FlowLLM helps you build an app, [give it a star on GitHub](https://github.com/FlowLLM-AI/flowllm).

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


## FlowLLM 0.4.6 deployment

Check a deployment with `flowdemo config check --config app.yaml`. Inspect a role with `flowdemo config explain --role viewer`. Try the bundled page locally with `flowdemo start service.web.enabled=true service.web.auth.type=anonymous`. Use a new instance for 0.4.6. See the [configuration reference](https://flowllm-ai.github.io/flowllm/docs/en/reference/02-configuration/).
