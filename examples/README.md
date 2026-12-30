# FlowDemo

[简体中文](README_ZH.md)

**FlowDemo** is a small FlowLLM application you can edit. Ask which languages it speaks, greet someone, then change a template and see the same reply in your terminal and an agent’s tool call.

The [application](flowdemo/core/application.py) inherits `FlowLLMApp`. Its [defaults](flowdemo/builtin/config/default.yaml) select the Greeting plugin. The same package also ships News, which you can try independently.

![One greeting through CLI, HTTP, MCP and the Python SDK](../docs/figure/flowllm-design-animated.svg)

## 🚀 Quick start

Open two terminals in the FlowLLM repository root with the same Python 3.11+ environment on Linux or macOS. Use a free port 8080 or follow the [installation and port guide](../docs/en/start/quickstart.md).

### 1. Install FlowDemo

FlowDemo lives in this repository. Choose where to get its FlowLLM dependency in terminal A.

**FlowLLM from PyPI · edit the example**

```sh
pip install -e ./examples
```

**FlowLLM from source · edit the framework and the example**

```sh
pip install -e . -e ./examples
```

### 2. Start FlowDemo

Leave terminal A running.

```sh
flowdemo start
```

### 3. Verify the service

In terminal B, send your first greeting.

```sh
flowdemo greet name=Flow
```

Expect **Hello, Flow!** You have called the `greet` job with its default language.

### 5-minute demo · Change the language

In terminal B, inspect the live schema.

```sh
flowdemo help name=greet
```

List the language codes and explicitly select English.

```sh
flowdemo languages
flowdemo greet name=Flow language=en
```

The first call returns `["en", "zh"]`. Try these variations and compare the results.

| Command | What to look for |
| --- | --- |
| `flowdemo greet` | The default name produces `Hello, flowllm!` |
| `flowdemo greet name=Lin language=zh --json` | `answer` contains the Chinese greeting and `metadata.job` is `greet` |
| `flowdemo greet name=Flow language=fr` | Input validation rejects French and the command exits with a nonzero status |

## 🔌 Let an agent try it

Give the agent CLI access or [connect it over MCP](../docs/en/guide/agents.md). The [sample Skill](../docs/en/guide/skill.md) describes the two calls.

> Ask FlowDemo which languages it supports, then greet Lin in Chinese.

Look for `languages` followed by `greet` with `name=Lin` and `language=zh`. Compare the reply with the JSON response above. Then run `flowdemo daemon stop` in terminal B.

## 🧩 Follow the greeting through the code

| If you want to change… | Open |
| --- | --- |
| The accepted names and languages | [GreetRequest](flowdemo/plugins/greeting/schema/greet.py) |
| Which step handles a job | [Greeting manifest](flowdemo/plugins/greeting/plugin.yaml) |
| How a request reaches the component | [GreetStep and LanguagesStep](flowdemo/plugins/greeting/steps/greetings.py) |
| The greeting itself | [LocalGreeter](flowdemo/plugins/greeting/components/greeter/local.py) |

Change the English template in `LocalGreeter` to `Welcome, {name}!`. Run `flowdemo run greet name=Flow` to check the edit locally. You should see `Welcome, Flow!`.

## 📰 Try a second plugin

Run News on three source labels. This command selects only News for one invocation and leaves the app’s defaults unchanged.

```sh
flowdemo run 'plugins=["news"]' news_report 'sources=["A","B","A"]'
```

The result is `{"A": 2, "B": 1}`. See [how two applications load the same plugin](../docs/en/start/news.md).

## 📚 Next steps

[CLI, HTTP, MCP and Python SDK](../docs/en/reference/interfaces.md) · [Enable the web form](../docs/en/start/web.md) · [Build your own app](../docs/en/developers/first-app.md)
