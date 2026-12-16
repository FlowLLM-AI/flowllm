# FlowDemo

[简体中文](README_ZH.md)

FlowDemo is a bilingual greeting app built with FlowLLM. The `languages` and `greet` jobs share a [Greeter](flowdemo/greetings.py) and a single [application configuration](flowdemo/default.yaml).

## Run locally

From the FlowLLM repository root, install the framework and the app.

```sh
pip install -e . -e ./flowdemo
```

```sh
flowdemo start job=languages
flowdemo start job=greet name=Flow language=zh
```

The first job returns `["en", "zh"]`. The second returns `你好，Flow！`.

## Connect an agent

```sh
flowdemo start job=build_skill --output skills/flowdemo/SKILL.md
flowdemo start
```

Copy the generated `skills/flowdemo/` directory into your agent’s skills directory. Give it access to the `flowdemo` command or connect it to `http://127.0.0.1:8080/mcp`. Stop the service with `flowdemo daemon stop`.

[Build your first app](../docs/en/getting-started/02-first-app.md) · [CLI, MCP, HTTP and Python SDK](../docs/en/reference/01-api.md)
