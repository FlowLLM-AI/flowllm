# Connect an agent

[中文](../../zh/guide/agents.md)

Let an agent call FlowDemo from its terminal or an MCP client. Verify both the tools it discovers and the arguments it sends.

## 1. Check the running service

Follow the [quickstart](../start/quickstart.md#install-from-source-and-try-flowdemo) to run `flowdemo start` in terminal A. Inspect the live command in terminal B.

```sh
flowdemo help name=greet
```

Confirm that `language` accepts `en`. For protected services set `FLOWDEMO_TOKEN` in the agent’s environment or configure a bearer token for MCP. To describe the workflow, install the [hand-written Skill](skill.md) and reload it.

## 2. Choose an interface

### CLI

Test in the agent’s shell.

<!-- example agent -->

```sh
flowdemo languages
flowdemo greet name=Flow language=en
```

If the command is missing, check `command -v flowdemo`. For a remote service, set `FLOWDEMO_URL` in the agent’s environment to the service root URL. The CLI appends the job name.

### MCP

| Setting | Value |
| --- | --- |
| Connection name | `flowdemo` or a name of your choice |
| Transport | Streamable HTTP |
| URL | `http://127.0.0.1:8080/mcp` |
| Authentication | The local default needs no token. Configure a bearer token if the service requires one. |
| Tool and arguments | Call `languages` with `{}`, then `greet` with `{"name":"Flow","language":"en"}` |

Refresh the tool list. The [example configuration](../../../examples/flowdemo/builtin/config/default.yaml) publishes `greet` and `languages` over MCP. For an agent in a container, use an address reachable from that container and configure access as described in [Deployment](deployment.md).

### Management jobs

Management jobs are hidden by default. Publishing `manage_service` grants control of worker restarts to anyone who can call this service.

## 3. Verify the tool call

> Use FlowDemo to list the supported languages, then greet Flow in English.

Check that `languages` returned `["en", "zh"]` and `greet` returned `Hello, Flow!`. If the agent skipped the tool, check skill loading and permissions.

| Symptom | What to check |
| --- | --- |
| The agent sees only `version`, `help` and `health_check` | Check the address and confirm you started `flowdemo` |
| The tool appears as `flowdemo_greet` | Check `service.mcp.prefix` and client aliases. Use the name listed by the connection. |
| The tool is visible but the call fails | Read `metadata.error` and check the token, argument types, and required fields |
| Finished testing | Run `flowdemo daemon stop` in the same workspace |

[Write an agent Skill](skill.md) · [Interfaces](../reference/interfaces.md) · [Documentation](../index.md)
