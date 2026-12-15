# Connect an agent

[中文](../../zh/getting-started/04-agent.md)

## 1. Prepare the tool and its instructions

[Install FlowApp](01-quickstart.md). Add `language=zh` to generate Chinese instructions.

```sh
flowapp build skill
flowapp start
```

Copy `skills/flowapp/` into the agent’s skills directory and reload its skills.

## 2. Choose an interface

### CLI

Test in the agent’s shell.

```sh
flowapp demo name=Flow
```

If the command is missing, check `command -v flowapp`. For a remote service, set `FLOWLLM_URL` in the agent’s environment to the service root URL. The CLI appends `/demo`.

### MCP

| Setting | Value |
| --- | --- |
| Connection name | `flowapp` or a name of your choice |
| Transport | Streamable HTTP |
| URL | `http://127.0.0.1:8080/mcp` |
| Authentication | The local default needs no token. Configure a bearer token if the service requires one. |
| Tool and arguments | Call `demo` with `{"name":"Flow"}` |

Refresh the tool list. The [example configuration](../../flowapp/flowapp/default.yaml) publishes only `demo` over MCP. For an agent in a container, use an address reachable from that container and configure access as described in [Deployment](../operations/01-deployment.md).

## 3. Verify the tool call

> Use FlowApp to greet Flow. Return the tool’s answer directly.

Verify `name=Flow` in the tool call and `Hello, Flow!` in `answer`. If the agent skipped the tool, check skill loading and permissions.

| Symptom | What to check |
| --- | --- |
| The agent sees only `version`, `help`, and `health_check` | Verify that you ran `flowapp start` and connected to its port |
| The tool appears as `flowapp_demo` | Check `service.mcp.prefix` and client aliases. Use the name listed by the connection. |
| The tool is visible but the call fails | Read `metadata.error` and check the token, argument types, and required fields |
| Finished testing | Run `flowapp daemon stop` in the same workspace |

[Generate an agent skill](03-skill.md) · [Interfaces](../reference/01-api.md) · [Documentation](../index.md)
