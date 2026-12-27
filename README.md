<h1 align="center">
  <a href="https://flowllm-ai.github.io/flowllm/"><img src="https://raw.githubusercontent.com/flowllm-ai/flowllm/main/docs/figure/logo.svg" alt="FlowLLM" width="440"></a>
</h1>

<p align="center">
  <strong>Reference application and machine metrics plugin for the reme.app framework.</strong>
</p>

<p align="center">
  <a href="https://flowllm-ai.github.io/flowllm/start/quickstart/"><img src="https://img.shields.io/badge/Python-3.11%2B-2577bd?style=flat-square&amp;logo=python&amp;logoColor=white" alt="Python 3.11+"></a>
  <a href="https://pypi.org/project/flowllm/"><img src="https://img.shields.io/pypi/v/flowllm?style=flat-square&amp;logo=pypi&amp;logoColor=white" alt="PyPI version"></a>
  <a href="https://pypi.org/project/flowllm/"><img src="https://img.shields.io/pypi/dm/flowllm?label=&amp;style=flat-square&amp;logo=pypi&amp;logoColor=white" alt="Monthly downloads"></a>
  <a href="https://github.com/FlowLLM-AI/flowllm/graphs/commit-activity"><img src="https://img.shields.io/github/commit-activity/m/FlowLLM-AI/flowllm?style=flat-square&amp;logo=github&amp;logoColor=white" alt="GitHub monthly commits"></a>
  <a href="https://github.com/flowllm-ai/flowllm/blob/main/LICENSE"><img src="https://img.shields.io/badge/-Apache--2.0-2577bd?style=flat-square&amp;logo=apache&amp;logoColor=white" alt="Apache 2.0"></a>
  <br>
  <a href="https://flowllm-ai.github.io/flowllm/guide/skill/"><img src="https://img.shields.io/badge/-Agent_Skill-6753d5?style=flat-square&amp;logo=github&amp;logoColor=white" alt="Write an agent Skill"></a>
  <a href="https://flowllm-ai.github.io/flowllm/start/overview/"><img src="https://img.shields.io/badge/-Docs-00877d?style=flat-square&amp;logo=readthedocs&amp;logoColor=white" alt="English documentation"></a>
  <a href="https://deepwiki.com/FlowLLM-AI/flowllm"><img src="https://img.shields.io/badge/DeepWiki-Ask_Devin-152E57?style=flat-square&amp;logo=readme&amp;logoColor=white" alt="Ask DeepWiki about FlowLLM"></a>
  <a href="https://flowllm-ai.github.io/flowllm/developers/readme/"><img src="https://img.shields.io/badge/-English-2577bd?style=flat-square&amp;logo=googletranslate&amp;logoColor=white" alt="English"></a>
  <a href="https://flowllm-ai.github.io/flowllm/zh/developers/readme/"><img src="https://img.shields.io/badge/-Simplified_Chinese-df8014?style=flat-square&amp;logo=googletranslate&amp;logoColor=white" alt="简体中文"></a>
</p>

## What is FlowLLM?

FlowLLM is a reference application for `reme.app`. It includes a plugin for checking host metrics. This repository also contains **FlowDemo**, a small application you can run and adapt.

The source example starts with a greeting. Define its input and behavior once in Python, then call it from the CLI, HTTP or an MCP client. The Python SDK runs the same job inside your program.

<img src="https://raw.githubusercontent.com/flowllm-ai/flowllm/main/docs/figure/flowllm-design-animated.svg" width="100%" alt="CLI, HTTP and MCP call the FlowDemo service. The SDK calls the same greet job in process.">

## What can you try?

| Goal | Start with | What to check |
| --- | --- | --- |
| Reproduce an agent’s greeting in your shell | FlowDemo | `greet` accepts the same name and language from the CLI and MCP |
| Share a plugin between applications | [News](https://flowllm-ai.github.io/flowllm/start/news/) | The same three labels produce the same counts in either app |
| Keep host information private | [Machine](https://flowllm-ai.github.io/flowllm/guide/machine/) | FlowLLM loads the plugin at startup and keeps `machine_status` internal by default |

## Quickstart

Choose one route. Use two terminals in the same Python 3.11+ environment on Linux or macOS. Neither service needs a model or API key for these examples.

### Run FlowLLM from PyPI

Use this route to run the reference application. You get the Machine plugin and the built-in jobs. FlowDemo and News are separate examples from the source tree.

In terminal A, install the package and leave the service running.

```sh
pip install flowllm
flowllm start
```

In terminal B, use the same directory and Python environment. The default address is `http://127.0.0.1:8080`.

```sh
flowllm health_check --json
flowllm version
flowllm help
```

Check `answer.ready` for `true`, then check the version and the list of public jobs. The default service publishes `health_check`, `version` and `help`. Host metrics stay private.

Stop the service in terminal B before reusing port 8080.

```sh
flowllm daemon stop
```

To sample metrics, follow [Read host metrics](https://flowllm-ai.github.io/flowllm/guide/machine/).

### Install from source and try FlowDemo

Choose this route to edit the app or try the examples. It is independent of the PyPI route. In terminal A, install both the reference app (`.`) and the example project (`./examples`) in a fresh environment. The example adds the `flowdemo` command and the optional News plugin.

```sh
git clone https://github.com/FlowLLM-AI/flowllm.git
cd flowllm
pip install -e . -e ./examples
```

```sh
flowdemo start
```

Leave terminal A running. FlowDemo listens on `http://127.0.0.1:8080` by default. Open terminal B in the cloned `flowllm/` directory so both terminals use the same workspace.

**Terminal B · Send your first request**

```sh
flowdemo greet name=Flow
```

The CLI prints **Hello, Flow!** In terminal B, list the supported languages, then change the name and inspect the full response.

```sh
flowdemo languages
flowdemo greet name=Lin language=en --json
```

The first call lists `["en", "zh"]`. The second response has `Hello, Lin!` in `answer` and `greet` in `metadata.job`.

[Installation and ports](https://flowllm-ai.github.io/flowllm/start/quickstart/) · [Try the web page](https://flowllm-ai.github.io/flowllm/start/web/) · [Explore the interactive examples](https://flowllm-ai.github.io/flowllm/#examples)

## Give your agent access to FlowDemo

In terminal B, inspect the live input schema before you connect an agent.

```sh
flowdemo help name=greet
```

Give your agent access to `flowdemo` in a terminal or connect it to `http://127.0.0.1:8080/mcp`. Optionally install the hand-written Skill linked below. Then try this prompt.

> Use FlowDemo to list the supported languages, then greet Flow in English.

Look for two calls in the agent’s history.

1. `languages` returns `["en", "zh"]`.
2. `greet` receives `name=Flow` and `language=en` and returns **Hello, Flow!**

[Read the sample Skill](https://flowllm-ai.github.io/flowllm/guide/skill/) · [Connect an agent and verify its calls](https://flowllm-ai.github.io/flowllm/guide/agents/)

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
  "${FLOWDEMO_URL:-http://127.0.0.1:8080}/jobs/greet"
```

Local requests work without a token by default. If authentication is enabled, add `-H "Authorization: Bearer $FLOWDEMO_TOKEN"` to `curl`.

</details>

<details>
<summary>MCP · Call the greet tool with FastMCP</summary>

```python
import asyncio
import os
from fastmcp import Client

async def main():
    url = os.getenv("FLOWDEMO_URL") or "http://127.0.0.1:8080"
    token = os.getenv("FLOWDEMO_TOKEN") or None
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

The CLI prints the greeting. HTTP returns it under `answer`. Both Python examples print it directly. [See requests, responses and errors](https://flowllm-ai.github.io/flowllm/reference/interfaces/)

**When you’re done**, run these commands in the directory where you started the service to check its status and stop it.

```sh
flowdemo daemon status
flowdemo daemon stop
```

## Build on the example

The [app configuration](https://github.com/FlowLLM-AI/flowllm/blob/main/examples/flowdemo/builtin/config/default.yaml) connects the `greet` job to `GreetStep`. Each request gets a new step. The step uses `Ref(Greeter)` to access the app’s shared greeting component.

<!-- example tool -->

```python
@register("greet_step")
class GreetStep(BaseStep):
    input_model = GreetRequest
    greeter = Ref(Greeter)

    async def execute(self, ctx):
        return self.greeter.greet(ctx.request.name, ctx.request.language)
```

Change the English template in [`Greeter.templates`](https://github.com/FlowLLM-AI/flowllm/blob/main/examples/flowdemo/core/components/greeter.py) to `Welcome, {name}!`. Start the service again and run `flowdemo greet name=Flow language=en` in terminal B. You’ll see **Welcome, Flow!** The HTTP and MCP examples will return the new greeting too. Stop it with `flowdemo daemon stop` before switching apps.

## Share News between apps

Use the source installation above for this step. Stop FlowDemo to free port 8080. In terminal A, launch FlowLLM with both Machine and News.

```sh
flowllm start 'plugins=["machine","news"]'
```

In terminal B, count three items by source. The request provides all the data.

```sh
flowllm news_report 'sources=["A","B","A"]'
flowllm daemon stop
```

Expect `{"A": 2, "B": 1}`. The plugin comes from the example package you installed earlier. [Try it in both apps](https://flowllm-ai.github.io/flowllm/start/news/) or [inspect host metrics](https://flowllm-ai.github.io/flowllm/guide/machine/). Machine is loaded, but its metrics stay private until you explicitly expose `machine_status`.

[Build your first app](https://flowllm-ai.github.io/flowllm/developers/first-app/) · [Embed an app in Python](https://flowllm-ai.github.io/flowllm/developers/embedding/) · [Develop a plugin](https://flowllm-ai.github.io/flowllm/developers/plugins/)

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
| Get started | [Overview](https://flowllm-ai.github.io/flowllm/start/overview/) · [Installation](https://flowllm-ai.github.io/flowllm/start/quickstart/) · [FlowDemo](https://flowllm-ai.github.io/flowllm/start/flowdemo/) · [Web page](https://flowllm-ai.github.io/flowllm/start/web/) · [Count sources](https://flowllm-ai.github.io/flowllm/start/news/) |
| How it works | [Architecture](https://flowllm-ai.github.io/flowllm/concepts/architecture/) · [Steps and components](https://flowllm-ai.github.io/flowllm/concepts/steps/) · [Jobs and schedules](https://flowllm-ai.github.io/flowllm/concepts/jobs/) · [Independent tasks](https://flowllm-ai.github.io/flowllm/concepts/tasks/) |
| User guide | [Write a Skill](https://flowllm-ai.github.io/flowllm/guide/skill/) · [Connect an agent](https://flowllm-ai.github.io/flowllm/guide/agents/) · [Deployment](https://flowllm-ai.github.io/flowllm/guide/deployment/) · [Troubleshooting](https://flowllm-ai.github.io/flowllm/guide/troubleshooting/) · [Machine metrics](https://flowllm-ai.github.io/flowllm/guide/machine/) |
| Developers | [First app](https://flowllm-ai.github.io/flowllm/developers/first-app/) · [Embedding](https://flowllm-ai.github.io/flowllm/developers/embedding/) · [Plugins](https://flowllm-ai.github.io/flowllm/developers/plugins/) · [Contributing](https://flowllm-ai.github.io/flowllm/developers/contributing/) · [Test a plugin](https://flowllm-ai.github.io/flowllm/developers/testing/) |
| API reference | [Interfaces](https://flowllm-ai.github.io/flowllm/reference/interfaces/) · [Configuration](https://flowllm-ai.github.io/flowllm/reference/configuration/) · [Built-in jobs](https://flowllm-ai.github.io/flowllm/reference/builtin-jobs/) |

## Related projects

- **[Finance MCP](https://github.com/FlowLLM-AI/finance-mcp)** [uses `reme.app`](https://github.com/FlowLLM-AI/finance-mcp/blob/main/finance_mcp/core/application.py) to download CLS news and Binance spot candles to local files.
- **[AxonX](https://github.com/FlowLLM-AI/AxonX)** [uses `reme.app`](https://github.com/FlowLLM-AI/AxonX/blob/main/axonx/core/application.py) to launch quantitative research tasks and lets you compare backtest results in Studio.

## Contributing

[Open an issue](https://github.com/FlowLLM-AI/flowllm/issues/new/choose) to ask a question, report a bug or suggest a feature. Read the [contributing guide](https://flowllm-ai.github.io/flowllm/developers/contributing/) before submitting code, examples or documentation. [Report security issues privately](https://github.com/FlowLLM-AI/flowllm/security/advisories/new).

## License

FlowLLM is licensed under the [Apache License 2.0](https://github.com/flowllm-ai/flowllm/blob/main/LICENSE).
