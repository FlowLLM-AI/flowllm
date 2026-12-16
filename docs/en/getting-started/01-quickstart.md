# Quickstart

[中文](../../zh/getting-started/01-quickstart.md)

## 1. Install and run FlowDemo

Use Python 3.11 or later on Linux or macOS.

**Install**

<!-- example setup -->

```sh
git clone https://github.com/FlowLLM-AI/flowllm.git
cd flowllm
pip install -e . -e ./flowdemo
```

**Run**

<!-- example run -->

```sh
flowdemo start job=greet name=Flow
```

**Sample output** · [Full response](../reference/01-api.md#response-fields)

```json
{
  "success": true,
  "answer": "Hello, Flow!",
  "metadata": { "job": "greet" }
}
```

## 2. Start the application

`start job=...` runs one job and exits. For repeated calls, start the service in one terminal.

```sh
flowdemo start
```

In a second terminal, list the languages and use the Chinese greeting.

```sh
flowdemo languages
flowdemo greet name=Flow language=zh
```

The two calls return `["en", "zh"]` and `"你好，Flow！"` in `answer`. Check readiness with `flowdemo health_check`. HTTP and MCP share `http://127.0.0.1:8080`. The [Python SDK](../reference/01-api.md#python-sdk) can run the same application directly.

## 3. Generate the agent guide

```sh
flowdemo build_skill --output skills/flowdemo/SKILL.md
```

Open `skills/flowdemo/SKILL.md` to see the commands and MCP tools. Stop the service from its launch directory with `flowdemo daemon stop`.

Next → [Build your first app](02-first-app.md) · [Documentation](../index.md)
