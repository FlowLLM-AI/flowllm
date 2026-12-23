<h1 align="center">
  <a href="https://flowllm-ai.github.io/flowllm/"><img src="https://raw.githubusercontent.com/flowllm-ai/flowllm/main/docs/figure/logo.svg" alt="FlowLLM" width="440"></a>
</h1>

<p align="center">
  <strong>A lightweight Python framework for building agent-ready applications.</strong>
</p>

<p align="center">
  <a href="https://flowllm-ai.github.io/flowllm/start/quickstart/"><img src="https://img.shields.io/badge/Python-3.11%2B-2577bd?style=flat-square&amp;logo=python&amp;logoColor=white" alt="Python 3.11+"></a>
  <a href="https://pypi.org/project/flowllm/"><img src="https://img.shields.io/pypi/v/flowllm?style=flat-square&amp;logo=pypi&amp;logoColor=white" alt="PyPI version"></a>
  <a href="https://pypi.org/project/flowllm/"><img src="https://img.shields.io/pypi/dm/flowllm?label=&amp;style=flat-square&amp;logo=pypi&amp;logoColor=white" alt="Monthly downloads"></a>
  <a href="https://github.com/FlowLLM-AI/flowllm/graphs/commit-activity"><img src="https://img.shields.io/github/commit-activity/m/FlowLLM-AI/flowllm?style=flat-square&amp;logo=github&amp;logoColor=white" alt="GitHub monthly commits"></a>
  <a href="https://github.com/flowllm-ai/flowllm/blob/main/LICENSE"><img src="https://img.shields.io/badge/-Apache--2.0-2577bd?style=flat-square&amp;logo=apache&amp;logoColor=white" alt="Apache 2.0"></a>
  <br>
  <a href="https://flowllm-ai.github.io/flowllm/guide/skill/"><img src="https://img.shields.io/badge/-Agent_Skill-6753d5?style=flat-square&amp;logo=github&amp;logoColor=white" alt="Generate an agent skill"></a>
  <a href="https://flowllm-ai.github.io/flowllm/start/overview/"><img src="https://img.shields.io/badge/-Docs-00877d?style=flat-square&amp;logo=readthedocs&amp;logoColor=white" alt="English documentation"></a>
  <a href="https://deepwiki.com/FlowLLM-AI/flowllm"><img src="https://img.shields.io/badge/DeepWiki-Ask_Devin-152E57?style=flat-square&amp;logo=readme&amp;logoColor=white" alt="Ask DeepWiki about FlowLLM"></a>
  <a href="https://flowllm-ai.github.io/flowllm/developers/readme/"><img src="https://img.shields.io/badge/-English-2577bd?style=flat-square&amp;logo=googletranslate&amp;logoColor=white" alt="English"></a>
  <a href="https://flowllm-ai.github.io/flowllm/zh/developers/readme/"><img src="https://img.shields.io/badge/-%E7%AE%80%E4%BD%93%E4%B8%AD%E6%96%87-df8014?style=flat-square&amp;logo=googletranslate&amp;logoColor=white" alt="简体中文"></a>
</p>

## What is FlowLLM?

FlowLLM helps you turn Python code into applications that AI agents can use. Write an operation once, test it in your terminal and let agents call it through the CLI or MCP. Other programs can call the same code over HTTP or through the Python SDK.

Once the app is running, use `build_skill` to generate **`SKILL.md`**. This guide tells agents which tools they can use, what each tool does and how to pass arguments.

<img src="https://raw.githubusercontent.com/flowllm-ai/flowllm/main/docs/figure/flowllm-design-animated.svg" width="100%" alt="FlowDemo exposes one greeting through CLI, MCP, HTTP and the Python SDK. Its generated SKILL.md guides the agent.">

## Why FlowLLM?

[Finance MCP](https://github.com/FlowLLM-AI/finance-mcp) is a financial data service built with FlowLLM. Ask an agent for the five latest news items from CLS and it can use `news_read` to look them up.

- **Reproduce an agent’s call in your terminal.** When the agent calls `news_read` over MCP, you can run `finance-mcp news_read source=cls limit=5` to repeat the query. Both use the [same Python implementation](https://github.com/FlowLLM-AI/finance-mcp/blob/main/finance_mcp/steps/news/query.py).
- **Define parameters once.** The definitions of `source` and `limit` drive request validation, MCP tool descriptions and [skill generation](https://flowllm-ai.github.io/flowllm/guide/skill/). Regenerate the guide when the parameters change.
- **Control access by role.** The [default configuration](https://github.com/FlowLLM-AI/finance-mcp/blob/main/finance_mcp/builtin/config/default.yaml) lets the `public` role read news but prevents it from starting downloads. FlowLLM checks permissions when generating the guide and on every call.
- **Collect on a schedule and query on demand.** Finance MCP uses [FlowLLM schedules](https://flowllm-ai.github.io/flowllm/concepts/jobs/#schedule-an-existing-job) to collect news every five minutes. Agents can query local data without waiting for another download.

## Quickstart

[FlowDemo](https://flowllm-ai.github.io/flowllm/start/flowdemo/) is a bilingual greeting app. It offers two operations, which FlowLLM calls **jobs**. `languages` lists the supported languages and `greet` returns a greeting in the language you choose.

Open two terminals on Linux or macOS. Use the same Python 3.11+ environment in both. The example runs without a model or API key.

**Terminal A · Install and start FlowDemo**

```sh
git clone https://github.com/FlowLLM-AI/flowllm.git
cd flowllm
pip install -e . -e ./flowdemo
```

```sh
flowdemo start
```

Leave terminal A running. The service listens on `http://127.0.0.1:8080` by default.

**Terminal B · Send your first request**

```sh
flowdemo greet name=Flow
```

Look for `"answer": "Hello, Flow!"` in the response. Try replacing `Flow` with your own name.

[Installation and ports](https://flowllm-ai.github.io/flowllm/start/quickstart/) · [Try the web page](https://flowllm-ai.github.io/flowllm/start/web/) · [Explore the interactive examples](https://flowllm-ai.github.io/flowllm/#examples)

## Give your agent access to FlowDemo

In terminal B, export a guide to the CLI commands, MCP tools and parameters available to the current caller.

```sh
flowdemo build_skill language=en --output skills/flowdemo/SKILL.md
```

Copy `skills/flowdemo/` to your agent’s skills directory and reload its skills. Make sure the agent can run `flowdemo` in its shell or connect to `http://127.0.0.1:8080/mcp`. Then ask it to try the app.

> Use FlowDemo to list the supported languages, then greet Flow in English.

Look for two calls in the agent’s history.

1. `languages` returns `["en", "zh"]`.
2. `greet` receives `name=Flow` and `language=en` and returns **Hello, Flow!**

[Inspect the generated skill](https://flowllm-ai.github.io/flowllm/guide/skill/) · [Connect an agent and verify its calls](https://flowllm-ai.github.io/flowllm/guide/agents/)

## Call the same job from different clients

Each example greets Flow in English. The CLI, HTTP and MCP clients share the service in terminal A. The Python SDK runs the app in the current process.

<details>
<summary>CLI · Choose a language in terminal B</summary>

```sh
flowdemo greet name=Flow language=en
```

</details>

<details>
<summary>HTTP · Send JSON to /jobs/greet</summary>

```sh
curl --json '{"name":"Flow","language":"en"}' \
  "${FLOWLLM_URL:-http://127.0.0.1:8080}/jobs/greet"
```

Local requests work without a token by default. If authentication is enabled, add `-H "Authorization: Bearer $FLOWLLM_TOKEN"` to `curl`.

</details>

<details>
<summary>MCP · Call the greet tool with FastMCP</summary>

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
<summary>Python SDK · Run FlowDemo in your own program</summary>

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

The CLI and HTTP responses contain the greeting in `answer`. Both Python examples print it directly. [See requests, responses and errors](https://flowllm-ai.github.io/flowllm/reference/interfaces/)

**When you’re done**, run these commands in the directory where you started the service to check its status and stop it.

```sh
flowdemo daemon status
flowdemo daemon stop
```

## Build on the example

The [app configuration](https://github.com/FlowLLM-AI/flowllm/blob/main/flowdemo/flowdemo/default.yaml) connects the `greet` job to `GreetStep`. Each request gets a new step. The step uses `Ref(Greeter)` to access the app’s shared greeting component.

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

Change the English template in [`Greeter.templates`](https://github.com/FlowLLM-AI/flowllm/blob/main/flowdemo/flowdemo/greetings.py) to `Welcome, {name}!`. Start the service again and run `flowdemo greet name=Flow language=en` in terminal B. You’ll see **Welcome, Flow!** The HTTP and MCP examples will return the new greeting too.

[Build your first app](https://flowllm-ai.github.io/flowllm/developers/first-app/) · [Embed FlowLLM in Python](https://flowllm-ai.github.io/flowllm/developers/embedding/) · [Develop a plugin](https://flowllm-ai.github.io/flowllm/developers/plugins/)

<details>
<summary>What if a job needs to stream, run on a schedule or keep working through a restart?</summary>

![A JSON job returns one answer, a stream sends chunks, an interval repeats after a delay and cron runs on a schedule.](https://raw.githubusercontent.com/flowllm-ai/flowllm/main/docs/figure/jobs.svg)

- **Send partial results** with a [streaming job](https://flowllm-ai.github.io/flowllm/concepts/jobs/#requests-and-streaming).
- **Run an existing JSON job on a timer** with an [interval or cron schedule](https://flowllm-ai.github.io/flowllm/concepts/jobs/#schedule-an-existing-job).
- **Run a long computation** as an [independent task](https://flowllm-ai.github.io/flowllm/concepts/tasks/). You can track it with the same task ID across worker restarts.

</details>

## Documentation

| Section | Guides |
| --- | --- |
| Get started | [Overview](https://flowllm-ai.github.io/flowllm/start/overview/) · [Installation](https://flowllm-ai.github.io/flowllm/start/quickstart/) · [FlowDemo](https://flowllm-ai.github.io/flowllm/start/flowdemo/) · [Web page](https://flowllm-ai.github.io/flowllm/start/web/) |
| How it works | [Architecture](https://flowllm-ai.github.io/flowllm/concepts/architecture/) · [Steps and components](https://flowllm-ai.github.io/flowllm/concepts/steps/) · [Jobs and schedules](https://flowllm-ai.github.io/flowllm/concepts/jobs/) · [Independent tasks](https://flowllm-ai.github.io/flowllm/concepts/tasks/) |
| User guide | [Generate a skill](https://flowllm-ai.github.io/flowllm/guide/skill/) · [Connect an agent](https://flowllm-ai.github.io/flowllm/guide/agents/) · [Deployment](https://flowllm-ai.github.io/flowllm/guide/deployment/) · [Troubleshooting](https://flowllm-ai.github.io/flowllm/guide/troubleshooting/) |
| Developers | [First app](https://flowllm-ai.github.io/flowllm/developers/first-app/) · [Embedding](https://flowllm-ai.github.io/flowllm/developers/embedding/) · [Plugins](https://flowllm-ai.github.io/flowllm/developers/plugins/) · [Contributing](https://flowllm-ai.github.io/flowllm/developers/contributing/) |
| API reference | [Interfaces](https://flowllm-ai.github.io/flowllm/reference/interfaces/) · [Configuration](https://flowllm-ai.github.io/flowllm/reference/configuration/) · [Built-in jobs](https://flowllm-ai.github.io/flowllm/reference/builtin-jobs/) |

## Related projects

- **[Finance MCP](https://github.com/FlowLLM-AI/finance-mcp)** [uses FlowLLM](https://github.com/FlowLLM-AI/finance-mcp/blob/main/finance_mcp/app.py) to download CLS news and Binance spot candles to local files.
- **[AxonX](https://github.com/FlowLLM-AI/AxonX)** [uses FlowLLM](https://github.com/FlowLLM-AI/AxonX/blob/main/axonx/app.py) to launch quantitative research tasks and lets you compare backtest results in Studio.

## Contributing

[Open an issue](https://github.com/FlowLLM-AI/flowllm/issues/new/choose) to ask a question, report a bug or suggest a feature. Read the [contributing guide](https://flowllm-ai.github.io/flowllm/developers/contributing/) before submitting code, examples or documentation. [Report security issues privately](https://github.com/FlowLLM-AI/flowllm/security/advisories/new).

## License

FlowLLM is licensed under the [Apache License 2.0](https://github.com/flowllm-ai/flowllm/blob/main/LICENSE).
