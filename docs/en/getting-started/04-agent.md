# Connect an agent

[中文](../../zh/getting-started/04-agent.md)

Give the agent instructions and one working interface so it can greet Flow using FlowApp. [Install the example](01-quickstart.md) first. This guide uses the default configuration.

## 1. Prepare the tool and its instructions

Generate the skill and start FlowApp. For Chinese instructions, add `language=zh` to the first command. If FlowApp is already running with the default configuration, skip the second command.

```sh
flowapp build skill
flowapp start
```

Copy `skills/flowapp/` into the agent’s skills directory. Reload skills in the host and check that it can read `flowapp/SKILL.md`.

## 2. Choose an interface

### If your agent can run commands

Use the Python environment where you installed FlowApp. Test the command in the same terminal the agent uses.

```sh
flowapp demo name=Flow
```

If the command is missing, check `command -v flowapp`. For a remote service, set `FLOWLLM_URL` in the agent’s environment to the service root URL. The CLI appends `/demo`.

### If your agent supports MCP

Add a connection in the agent’s MCP settings.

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

Check the agent trace for the selected interface and `name=Flow`. Confirm `success=true` and look for `Hello, Flow!` in `answer`. If you see only a conversational reply, check that the host loaded the skill and allows CLI commands or MCP access.

| Symptom | What to check |
| --- | --- |
| The agent sees only `version`, `help`, and `health_check` | Verify that you ran `flowapp start` and connected to its port |
| The tool appears as `flowapp_demo` | Check `service.mcp.prefix` and client aliases. Use the name listed by the connection. |
| The tool is visible but the call fails | Read `metadata.error` and check the token, argument types, and required fields |
| Finished testing | Run `flowapp daemon stop` in the same workspace |

[Generate an agent skill](03-skill.md) · [Interfaces](../reference/01-api.md) · [Documentation](../index.md)
