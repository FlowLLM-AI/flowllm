> We merged FlowLLM’s core into the [ReMe repository](https://github.com/agentscope-ai/ReMe/tree/main/app) and continue to improve it alongside ReMe.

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
  <a href="https://flowllm-ai.github.io/flowllm/guide/skill/"><img src="https://img.shields.io/badge/-Agent_Skill-6753d5?style=flat-square&amp;logo=github&amp;logoColor=white" alt="Write an agent Skill"></a>
  <a href="https://flowllm-ai.github.io/flowllm/start/overview/"><img src="https://img.shields.io/badge/-Docs-00877d?style=flat-square&amp;logo=readthedocs&amp;logoColor=white" alt="English documentation"></a>
  <a href="https://deepwiki.com/FlowLLM-AI/flowllm"><img src="https://img.shields.io/badge/DeepWiki-Ask_Devin-152E57?style=flat-square&amp;logo=readme&amp;logoColor=white" alt="Ask DeepWiki about FlowLLM"></a>
  <a href="https://flowllm-ai.github.io/flowllm/developers/readme/"><img src="https://img.shields.io/badge/-English-2577bd?style=flat-square&amp;logo=googletranslate&amp;logoColor=white" alt="English"></a>
  <a href="https://flowllm-ai.github.io/flowllm/zh/developers/readme/"><img src="https://img.shields.io/badge/-Simplified_Chinese-df8014?style=flat-square&amp;logo=googletranslate&amp;logoColor=white" alt="简体中文"></a>
</p>

## 💡 What is FlowLLM?

A teammate wants a command, your web app needs an HTTP endpoint, and an agent needs a tool. When the inputs change, how many places do you have to update?

**FlowLLM** lets you define a job once in Python and call it from the **CLI, HTTP, MCP or Python SDK**. The same request model drives input validation, command help and the tool schema an agent sees.

- **Build an application.** [FlowDemo](https://flowllm-ai.github.io/flowllm/start/flowdemo/) turns a bilingual greeting into a command, a web form and an MCP tool. Follow a request all the way to the line that chooses the greeting.
- **Share a plugin.** Install [News](https://flowllm-ai.github.io/flowllm/start/news/) once and use it in two applications. Each app chooses its own plugins and which jobs to publish.

<img src="https://raw.githubusercontent.com/flowllm-ai/flowllm/main/docs/figure/flowllm-design-animated.svg" width="100%" alt="CLI, HTTP and MCP call the FlowDemo service. The SDK calls the same greet job in process.">

## ✨ Why FlowLLM?

| When you need to… | What you define | What you can check |
| --- | --- | --- |
| Reproduce an agent call | A typed [request](https://github.com/FlowLLM-AI/flowllm/blob/main/examples/flowdemo/plugins/greeting/schema/greet.py) | Try the agent’s exact arguments in your terminal |
| Reuse a client or model | A [component](https://flowllm-ai.github.io/flowllm/concepts/steps/) shared by steps | Two jobs use the same instance in a worker |
| Control what clients see | `expose` on each job | [Machine](https://flowllm-ai.github.io/flowllm/guide/machine/) loads by default and keeps host metrics private |
| Run work in the background | A [schedule](https://flowllm-ai.github.io/flowllm/concepts/jobs/) or a [managed task](https://flowllm-ai.github.io/flowllm/concepts/tasks/) | Run a job at a set time or track a computation across worker restarts |

## 📰 Latest updates

- **December 2026** · [Machine, Greeting and News now have separate plugin packages](https://github.com/FlowLLM-AI/flowllm/commit/40707ad2756c7ec3fac8fd3287f49b496ef1686d). The [plugin guide](https://flowllm-ai.github.io/flowllm/developers/plugins/) shows how each application selects the plugins it needs.

## 🚀 Quick start

Use Python 3.11+ on Linux or macOS. Open two terminals in the same Python environment. Neither example needs a model or an API key.

### 1. Install FlowLLM

Choose one method in **terminal A**. For the five-minute greeting demo, install from source.

**From PyPI**

```sh
pip install flowllm
```

**From source**

```sh
git clone https://github.com/FlowLLM-AI/flowllm.git
cd flowllm
pip install -e . -e ./examples
```

Both install the `flowllm` command and Machine. The source installation also adds `flowdemo` and the optional News plugin.

You can also run the FlowLLM reference app locally with [Docker Compose](https://flowllm-ai.github.io/flowllm/start/quickstart/#docker).

### 2. Start a service

In **terminal A**, choose one service and leave it running. Both use `http://127.0.0.1:8080` by default.

**FlowLLM · PyPI or source** starts the reference application with Machine.

```sh
flowllm start
```

**FlowDemo · source** starts the bilingual greeting application.

```sh
flowdemo start
```

### 3. Verify the service

In **terminal B**, enter the directory where you started the service and run the matching check.

**FlowLLM** · Confirm `answer.ready` is `true`, check the version and list the public jobs.

```sh
flowllm health_check --json
flowllm version
flowllm help
```

You should see `health_check`, `version` and `help`. The service keeps `machine_status` private. To inspect memory once, run the job in a separate local process. Check `answer.sections.memory.data.usage_percent`, then stop the service.

```sh
flowllm run jobs.machine_status.expose=true machine_status 'sections=["memory"]' --json
flowllm daemon stop
```

**FlowDemo** · Send a greeting and keep the service running for the demo.

```sh
flowdemo greet name=Flow
```

Expect **Hello, Flow!** [Installation and ports](https://flowllm-ai.github.io/flowllm/start/quickstart/) · [Interactive examples](https://flowllm-ai.github.io/flowllm/#examples)

### 5-minute FlowDemo walkthrough

**An agent tried to greet Flow in French and the call failed.** You can reproduce the problem with `flowdemo greet name=Flow language=fr`. Use terminal B to find a valid request and try it through another client.

**1. Inspect the inputs**

```sh
flowdemo help name=greet
```

Under `parameters.properties.language.enum`, find the language codes the request model accepts.

**2. Ask the running app, then retry**

```sh
flowdemo languages
```

The result is `["en", "zh"]`. Retry in English.

```sh
flowdemo greet name=Flow language=en
```

You get **Hello, Flow!** The request now passes validation.

**3. Repeat the same call from another client**

HTTP and MCP use the running service. The SDK runs the job in your Python process.

<details>
<summary>HTTP · Read the greeting from the answer field</summary>

```sh
curl --json '{"name":"Flow","language":"en"}' \
  "${FLOWDEMO_URL:-http://127.0.0.1:8080}/jobs/greet"
```

If you enabled authentication, add `-H "Authorization: Bearer $FLOWDEMO_TOKEN"` to the request.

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
<summary>Python SDK · Call the job in process</summary>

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

## 🔌 Connect your agent

Give the agent access to the `flowdemo` command or connect its MCP client to `http://127.0.0.1:8080/mcp`. The [sample Skill](https://flowllm-ai.github.io/flowllm/guide/skill/) teaches it how to choose a supported language.

> Use FlowDemo to list the available languages, then greet Flow in English.

Check the [tool calls](https://flowllm-ai.github.io/flowllm/guide/agents/). You should see `languages` followed by `greet` with `name=Flow` and `language=en`. When you finish, stop the service from terminal B.

```sh
flowdemo daemon stop
```

## 🧩 How FlowLLM works

### From a request to a greeting

The [Greeting manifest](https://github.com/FlowLLM-AI/flowllm/blob/main/examples/flowdemo/plugins/greeting/plugin.yaml) maps `greet` to the step below. For each call, FlowLLM validates the input and passes it to a new `GreetStep`. The step gets the configured greeter through `Ref`.

<!-- example tool -->

```python
@register("greet_step")
class GreetStep(BaseStep):
    input_model = GreetRequest
    greeter = Ref(BaseGreeter)

    async def execute(self, ctx: JobContext[GreetRequest]) -> str:
        return self.greeter.greet(ctx.request.name, ctx.request.language)
```

Both `greet` and `languages` use [LocalGreeter](https://github.com/FlowLLM-AI/flowllm/blob/main/examples/flowdemo/plugins/greeting/components/greeter/local.py). Change its English template to `Welcome, {name}!` and run the job locally from the editable checkout.

```sh
flowdemo run greet name=Flow language=en
```

The result is **Welcome, Flow!** Start FlowDemo again for the agent. To try the same change in a browser, [enable the web form with a token](https://flowllm-ai.github.io/flowllm/start/web/).

### One plugin in two applications

[FlowDemo](https://github.com/FlowLLM-AI/flowllm/blob/main/examples/flowdemo/core/application.py) subclasses `FlowLLMApp` and selects Greeting in its defaults. FlowLLM selects Machine. The [example package](https://github.com/FlowLLM-AI/flowllm/blob/main/examples/pyproject.toml) registers News for both applications.

```sh
flowdemo run 'plugins=["news"]' news_report 'sources=["A","B","A"]'
flowllm run 'plugins=["news"]' news_report 'sources=["A","B","A"]'
```

Each invocation selects only News and returns `{"A": 2, "B": 1}`. All three labels come from the request. No news feed or running service is needed.

## 🤝 Build and contribute

| Start with | Try this |
| --- | --- |
| [Your first application](https://flowllm-ai.github.io/flowllm/developers/first-app/) | Give a `FlowLLMApp` subclass its own name, defaults and CLI |
| [A reusable plugin](https://flowllm-ai.github.io/flowllm/developers/plugins/) | Package a request, step and component with a manifest, then [test it](https://flowllm-ai.github.io/flowllm/developers/testing/) |
| [An existing Python application](https://flowllm-ai.github.io/flowllm/developers/embedding/) | Start and close FlowLLM inside the host’s lifecycle |

Read the [contributing guide](https://flowllm-ai.github.io/flowllm/developers/contributing/) before sending a change. [Open an issue](https://github.com/FlowLLM-AI/flowllm/issues/new/choose) for a bug or feature request. [Report security issues privately](https://github.com/FlowLLM-AI/flowllm/security/advisories/new).

## 📚 Documentation

| Goal | Guides |
| --- | --- |
| Run an example | [Overview](https://flowllm-ai.github.io/flowllm/start/overview/) · [Installation](https://flowllm-ai.github.io/flowllm/start/quickstart/) · [FlowDemo](https://flowllm-ai.github.io/flowllm/start/flowdemo/) · [Web form](https://flowllm-ai.github.io/flowllm/start/web/) · [News](https://flowllm-ai.github.io/flowllm/start/news/) |
| Understand execution | [Architecture](https://flowllm-ai.github.io/flowllm/concepts/architecture/) · [Steps and components](https://flowllm-ai.github.io/flowllm/concepts/steps/) · [Jobs and schedules](https://flowllm-ai.github.io/flowllm/concepts/jobs/) · [Tasks](https://flowllm-ai.github.io/flowllm/concepts/tasks/) |
| Operate a service | [Agent setup](https://flowllm-ai.github.io/flowllm/guide/agents/) · [Skills](https://flowllm-ai.github.io/flowllm/guide/skill/) · [Machine metrics](https://flowllm-ai.github.io/flowllm/guide/machine/) · [Deployment](https://flowllm-ai.github.io/flowllm/guide/deployment/) · [Troubleshooting](https://flowllm-ai.github.io/flowllm/guide/troubleshooting/) |
| Look up a contract | [Interfaces](https://flowllm-ai.github.io/flowllm/reference/interfaces/) · [Configuration](https://flowllm-ai.github.io/flowllm/reference/configuration/) · [Built-in jobs](https://flowllm-ai.github.io/flowllm/reference/builtin-jobs/) |

For other applications built directly on `reme-app`, see [Finance MCP](https://github.com/FlowLLM-AI/finance-mcp) for financial data collection and replay, and [AxonX](https://github.com/FlowLLM-AI/AxonX) for research tasks and backtests.

## 👥 Contributors

Thank you to the [contributors](https://github.com/FlowLLM-AI/flowllm/graphs/contributors) who build the framework, test its examples and maintain both editions of the guides.

## ⚖️ License

FlowLLM is licensed under the [Apache License 2.0](https://github.com/FlowLLM-AI/flowllm/blob/main/LICENSE).
