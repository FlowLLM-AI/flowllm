# Connect an agent

[中文](../../zh/guide/agents.md)

Let an agent call FlowDemo from its terminal or an MCP client. Verify both the tools it discovers and the arguments it sends.

## 1. Start the service and generate a skill

[Install FlowDemo](../start/quickstart.md). If the service is not running, start it in terminal A.

```sh
# HTTP  http://127.0.0.1:8080
# MCP   http://127.0.0.1:8080/mcp
# Optional on loopback. Uncomment and replace the token to enable authentication.
# export FLOWLLM_TOKEN="<your-private-token>"

# Host and port are optional. For these defaults, run flowdemo start.
flowdemo start service.host=127.0.0.1 service.port=8080
```

In terminal B, use the agent’s credentials to generate the guide.

```sh
# Optional. Override the service root if the host or port changed.
# export FLOWLLM_URL="http://127.0.0.1:8080"
# Required only for authenticated services. Use a valid token for this server.
# export FLOWLLM_TOKEN="<your-private-token>"

flowdemo build_skill language=en --output skills/flowdemo/SKILL.md
```

Copy `skills/flowdemo/` to the agent’s skills directory and reload it. Local access needs no token by default. When authentication is enabled, set `FLOWLLM_TOKEN` for the CLI or supply the Bearer token in MCP. A restricted role needs access to `build_skill` to generate the guide.

## 2. Choose an interface

### CLI

Test in the agent’s shell.

<!-- example agent -->

```sh
flowdemo languages
flowdemo greet name=Flow language=en
```

If the command is missing, check `command -v flowdemo`. For a remote service, set `FLOWLLM_URL` in the agent’s environment to the service root URL. The CLI appends the job name.

### MCP

| Setting | Value |
| --- | --- |
| Connection name | `flowdemo` or a name of your choice |
| Transport | Streamable HTTP |
| URL | `http://127.0.0.1:8080/mcp` |
| Authentication | The local default needs no token. Configure a bearer token if the service requires one. |
| Tool and arguments | Call `languages` with `{}`, then `greet` with `{"name":"Flow","language":"en"}` |

Refresh the tool list. The [example configuration](../../../flowdemo/flowdemo/default.yaml) publishes `greet` and `languages` over MCP. For an agent in a container, use an address reachable from that container and configure access as described in [Deployment](deployment.md).

### Management jobs

Agents can use the management jobs published for their credentials over CLI or MCP. Generate the skill with the same credentials to see permitted actions. For a read-only agent, use `health_check` or grant selected `manage_jobs` actions in a [role](deployment.md). Publishing `manage_service` grants administrators access to worker controls, including restart.

## 3. Verify the tool call

> Use FlowDemo to list the supported languages, then greet Flow in English.

Check that `languages` returned `["en", "zh"]` and `greet` returned `Hello, Flow!`. If the agent skipped the tool, check skill loading and permissions.

| Symptom | What to check |
| --- | --- |
| The agent sees only `version`, `help`, `health_check`, and `build_skill` | Verify that you ran `flowdemo start` and connected to its port |
| The tool appears as `flowdemo_greet` | Check `service.mcp.prefix` and client aliases. Use the name listed by the connection. |
| The tool is visible but the call fails | Read `metadata.error` and check the token, argument types, and required fields |
| Finished testing | Run `flowdemo daemon stop` in the same workspace |

[Generate an agent skill](skill.md) · [Interfaces](../reference/interfaces.md) · [Documentation](../index.md)
