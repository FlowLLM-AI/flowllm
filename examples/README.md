# FlowDemo

[简体中文](README_ZH.md)

FlowDemo is a bilingual greeting app built with `flowllm`. The `languages` and `greet` jobs share a [LocalGreeter](flowdemo/plugins/greeting/components/greeter/local.py) and a single [Greeting manifest](flowdemo/plugins/greeting/plugin.yaml).

Install FlowLLM and FlowDemo from the same checkout. FlowDemo subclasses `FlowLLMApp` and uses its own defaults. The sample includes the optional News plugin. See the [source installation guide](../docs/en/start/quickstart.md).

![FlowDemo · CLI, HTTP, MCP and Python SDK](../docs/figure/flowllm-design-animated.svg)

## Quickstart

Open two terminals on Linux or macOS and use the same Python 3.11+ environment in both. If FlowLLM is using port 8080, run `flowllm daemon stop` from its launch directory first.

**1. Install from the FlowLLM repository root**

```sh
pip install -e . -e ./examples
```

**2. Start FlowDemo in terminal A and leave it running**

```sh
flowdemo start
```

**3. Call `greet` in terminal B**

```sh
flowdemo greet name=Flow
```

The CLI prints `Hello, Flow!`. Add `--json` for the full response. [Installation and startup options](../docs/en/start/quickstart.md)

## Change the greeting language

In terminal B, check the available languages and try a greeting in English.

```sh
flowdemo languages
flowdemo greet name=Flow language=en
```

The first command returns `["en", "zh"]`. The second prints `Hello, Flow!`. Try `language=zh` for Chinese. Omitting `language` selects English.

## Verify the request and response

| Check | Run in terminal B | Expected result |
| --- | --- | --- |
| Default name | `flowdemo greet` | `Hello, flowllm!` |
| Input validation | `flowdemo greet name=Flow language=fr` | The unsupported language fails validation and the CLI exits with a nonzero status |
| Complete response | `flowdemo greet name=Flow --json` | `answer` contains the greeting and `metadata.job` is `greet` |

The [interface examples](../docs/en/reference/interfaces.md) call the same job from CLI, HTTP, MCP and Python. The [web form](../docs/en/start/web.md) uses the same validation rules.

## Try the optional News plugin

[News](flowdemo/plugins/news/) ships with FlowDemo. The default service exposes greeting and built-in jobs. In terminal B, run a separate count without changing the service in terminal A.

```sh
flowdemo run 'plugins=["news"]' news_report 'sources=["A","B","A"]'
```

The result is `{"A": 2, "B": 1}`. This `run` counts only the current request. To verify the same plugin in two running services, follow [the News walkthrough](../docs/en/start/news.md).

## Connect an agent

```sh
flowdemo help name=greet
```

Use the [sample Skill](../docs/en/guide/skill.md) to teach your agent the workflow. Configure CLI or MCP access, then ask it to list languages and greet Flow.

When you finish, run `flowdemo daemon stop` in the launch directory.

[Startup and authentication](../docs/en/guide/deployment.md) · [Build your first app](../docs/en/developers/first-app.md)
