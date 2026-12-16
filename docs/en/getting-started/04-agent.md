# Connect an agent

[中文](../../zh/getting-started/04-agent.md)

## 1. Start FlowDemo and load its skill

[Install FlowDemo](01-quickstart.md). Add `language=zh` to generate Chinese instructions.

```sh
flowdemo start job=build_skill --output skills/flowdemo/SKILL.md
flowdemo start
```

Copy `skills/flowdemo/` into the agent’s skills directory and reload its skills.

## 2. Choose an interface

### CLI

Test in the agent’s shell.

```sh
flowdemo languages
flowdemo greet name=Flow language=zh
```

If the command is missing, check `command -v flowdemo`. For a remote service, set `FLOWLLM_URL` in the agent’s environment to the service root URL. The CLI appends the job name.

### MCP

| Setting | Value |
| --- | --- |
| Connection name | `flowdemo` or a name of your choice |
| Transport | Streamable HTTP |
| URL | `http://127.0.0.1:8080/mcp` |
| Authentication | The local default needs no token. Configure a bearer token if the service requires one. |
| Tool and arguments | Call `languages` with `{}`, then `greet` with `{"name":"Flow","language":"zh"}` |

Refresh the tool list. The [example configuration](../../../flowdemo/flowdemo/default.yaml) publishes `greet` and `languages` over MCP. For an agent in a container, use an address reachable from that container and configure access as described in [Deployment](../operations/01-deployment.md).

## 3. Verify the tool call

> Use FlowDemo to list the supported languages, then greet Flow in Chinese.

Check that `languages` returned `["en", "zh"]` and `greet` returned `你好，Flow！`. If the agent skipped the tool, check skill loading and permissions.

| Symptom | What to check |
| --- | --- |
| The agent sees only `version`, `help`, `health_check`, and `build_skill` | Verify that you ran `flowdemo start` and connected to its port |
| The tool appears as `flowdemo_greet` | Check `service.mcp.prefix` and client aliases. Use the name listed by the connection. |
| The tool is visible but the call fails | Read `metadata.error` and check the token, argument types, and required fields |
| Finished testing | Run `flowdemo daemon stop` in the same workspace |

[Generate an agent skill](03-skill.md) · [Interfaces](../reference/01-api.md) · [Documentation](../index.md)
