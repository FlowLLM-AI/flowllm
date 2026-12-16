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

Use the included FlowDemo application for this walkthrough. Use Python 3.11 or newer on Linux or macOS. Activate the same Python environment in both terminals.

**1. Install from source**

```sh
git clone https://github.com/FlowLLM-AI/flowllm.git
cd flowllm
pip install -e . -e ./flowdemo
```

**2. Start the service in terminal A and leave it running**

```sh
# HTTP  http://127.0.0.1:8080
# MCP   http://127.0.0.1:8080/mcp
# Optional on loopback. Uncomment and replace the token to enable authentication.
# export FLOWLLM_TOKEN="<your-private-token>"

# Host and port are optional. For these defaults, run flowdemo start.
flowdemo start service.host=127.0.0.1 service.port=8080
```

`flowdemo start` serves `greet` and `languages`. Use `flowllm start` to serve the framework alone and `flowllm version` to check it. [Four examples with the built-in app](https://flowllm-ai.github.io/flowllm/docs/en/reference/03-builtin-jobs/)

**The local service needs no token by default.** Once the server has `FLOWLLM_TOKEN` or role credentials, all remote calls require a token, including health checks. The CLI reads its environment. HTTP and MCP use `Authorization: Bearer <token>`. Non-loopback listeners require authentication.

To switch ports, run `flowdemo daemon stop` in the launch directory, then start with `flowdemo start service.host=127.0.0.1 service.port=8090 workspace_dir=.flowdemo`. Run `export FLOWLLM_URL=http://127.0.0.1:8090` in terminal B. The CLI, HTTP and MCP examples below all use this address.

**3. Check readiness and make a call in terminal B**

```sh
# Optional. Override the service root if the host or port changed.
# export FLOWLLM_URL="http://127.0.0.1:8080"
# Required only for authenticated services. Use a valid token for this server.
# export FLOWLLM_TOKEN="<your-private-token>"

flowdemo health_check
flowdemo greet name=Flow
```

Check that `answer.ready` is `true`. The second command calls `greet` and returns `Hello, Flow!` in `answer`.

Successful response, abbreviated · [Response fields](https://flowllm-ai.github.io/flowllm/docs/en/reference/01-api/#response-fields)

```json
{
  "success": true,
  "answer": "Hello, Flow!",
  "metadata": { "job": "greet" }
}
```

## Four ways to call the app

Try the same greeting in Chinese. Each example returns **你好，Flow！**

CLI, HTTP and MCP use the service in terminal A.

### CLI

```sh
flowdemo greet name=Flow language=zh
```

### HTTP

If authentication is enabled, add `-H "Authorization: Bearer $FLOWLLM_TOKEN"` to `curl`.

```sh
curl --json '{"name":"Flow","language":"zh"}' \
  "${FLOWLLM_URL:-http://127.0.0.1:8080}/greet"
```

### MCP

Call `greet` over Streamable HTTP. In an existing MCP client, pass `{"name":"Flow","language":"zh"}` as the tool arguments.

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

### Python SDK

Call the app in process without a server or token.

```python
import asyncio
from flowdemo import FlowDemo

async def main():
    async with FlowDemo() as app:
        result = await app.call("greet", name="Flow", language="zh")
        print(result.answer)

asyncio.run(main())
```

[API details and more examples](https://flowllm-ai.github.io/flowllm/docs/en/reference/01-api/) · [Startup options and authentication](https://flowllm-ai.github.io/flowllm/docs/en/operations/01-deployment/)

## Generate an agent skill

With the service running, use terminal B to save a guide. Copy the `skills/flowdemo/` folder to your agent’s skills directory and give it CLI or MCP access.

```sh
flowdemo build_skill language=en --output skills/flowdemo/SKILL.md
```

> Use FlowDemo to list supported languages, then greet Flow in Chinese.

The guide lists CLI commands and MCP tools visible to the caller. The agent can call `languages` and then `greet` to get `你好，Flow！`. [Connect an agent](https://flowllm-ai.github.io/flowllm/docs/en/getting-started/04-agent/)

## Check status and stop

Run these from the service launch directory. Repeat `workspace_dir=…` if you changed the workspace.

```sh
flowdemo daemon status
flowdemo daemon stop
```

For a one-off local run, use `flowdemo start job=greet name=Flow`. The `start job=…` form runs in the current process and exits without contacting the service.

## 🛠️ Build your first app

[FlowDemo](https://flowllm-ai.github.io/flowllm/flowdemo/) exposes [two jobs](https://github.com/flowllm-ai/flowllm/blob/main/flowdemo/flowdemo/default.yaml). `languages` lists the supported language codes and `greet` uses one to greet a person. Both share the same [`Greeter` component](https://github.com/flowllm-ai/flowllm/blob/main/flowdemo/flowdemo/greetings.py).

1. **Write a component.** Extend `BaseComponent` and declare the shared `Greeter` with `@register("local")`.
2. **Write a step.** Extend `BaseStep`, name it with `@register("greet_step")`, and use `Ref(Greeter)` to call the component in `execute()`.
3. **Define the app.** Export the classes in `greetings.py` through `__all__`. Extend `Application`, point `AppSpec` at the configuration file, and set `modules = (greetings,)`.
4. **Assemble a job.** In `default.yaml`, configure the component instance and add `greet_step` to `greet`. Restart the service and try `flowdemo greet name=Flow`.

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

## 🧩 FlowLLM apps and related projects

| GitHub repository | What you can do | Application code |
| --- | --- | --- |
| [Finance MCP](https://github.com/FlowLLM-AI/finance-mcp) | Download CLS news and Binance spot candles to local files. | [Built with FlowLLM](https://github.com/FlowLLM-AI/finance-mcp/blob/main/finance_mcp/app.py) |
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
