# Quickstart

[中文](../../zh/getting-started/01-quickstart.md)

Open two terminals on Linux or macOS and use the same Python 3.11+ environment in both. **For your first run, copy just the first code block in each step.** The tables show optional variations.

## 1. Install FlowLLM and FlowDemo

Run these commands in terminal A. The `-e` flag installs both packages in editable mode. Restart the service to pick up changes to the Python source.

<!-- example setup -->

```sh
git clone https://github.com/FlowLLM-AI/flowllm.git
cd flowllm
pip install -e . -e ./flowdemo
```

Once you’re in the repository root, you can replace the last line with any one of these commands.

| Goal | Install command | What changes |
| --- | --- | --- |
| Choose a Python interpreter | `python -m pip install -e . -e ./flowdemo` | Uses the pip that belongs to the current `python` |
| Create a virtual environment | `python3 -m venv .venv && source .venv/bin/activate && pip install -e . -e ./flowdemo` | In terminal B, run `source .venv/bin/activate` from the repository root too |
| Use uv | `uv pip install -e . -e ./flowdemo` | Installs into your active virtual environment with uv |
| Install a regular copy | `pip install . ./flowdemo` | Reinstall after changing the source |
| Develop and test | `pip install -e '.[dev]' -e ./flowdemo` | Includes testing, type checking and formatting tools |

## 2. Start FlowDemo in terminal A

<!-- example start -->

```sh
flowdemo start
```

Leave terminal A running. By default, FlowDemo listens on `http://127.0.0.1:8080`, accepts local calls without a token and stores its state in `.flowdemo/` under the launch directory. With these defaults, skip to [step 3](#3-call-greet-in-terminal-b).

### Change the address, workspace or token

Pick one row. Start the service in terminal A, then run the matching command in terminal B. To reuse a port or workspace, press `Ctrl+C` in terminal A to stop the previous service first.

| Goal | Terminal A · Start | Terminal B · Call |
| --- | --- | --- |
| Set the default address explicitly | `flowdemo start service.host=127.0.0.1 service.port=8080` | `flowdemo greet name=Flow` |
| Use another port if 8080 is busy | `flowdemo start service.port=8090` | `FLOWLLM_URL=http://127.0.0.1:8090 flowdemo greet name=Flow` |
| Run a second instance alongside the first | `flowdemo start workspace.root=.demo2 service.port=8091` | `FLOWLLM_URL=http://127.0.0.1:8091 flowdemo greet name=Flow` |
| Set several fields with a JSON object | `flowdemo start 'service={"host":"127.0.0.1","port":8090}'` | `FLOWLLM_URL=http://127.0.0.1:8090 flowdemo greet name=Flow` |
| Require a token | `FLOWLLM_TOKEN='<token>' flowdemo start` | `FLOWLLM_TOKEN='<token>' flowdemo greet name=Flow` |
| Choose a different server token variable | `DEMO_TOKEN='<token>' flowdemo start service.token_env=DEMO_TOKEN` | `FLOWLLM_TOKEN='<token>' flowdemo greet name=Flow` |

Set `FLOWLLM_URL` to the service root without `/jobs/greet` or `/mcp`. A variable before a command applies only to that call. To keep using port 8090, run `export FLOWLLM_URL=http://127.0.0.1:8090` in terminal B. Run `unset FLOWLLM_URL` to restore the default.

For the token examples, run `openssl rand -hex 32` once and replace both `<token>` placeholders with the same value. The last row changes the variable name on the server only. The client still reads `FLOWLLM_TOKEN`. Access from another machine requires authentication. See [deployment and authentication](../operations/01-deployment.md).

<details>
<summary>Combine a custom port, a separate workspace and authentication</summary>

Start the service in its own workspace in terminal A.

```sh
FLOWLLM_TOKEN='<token>' flowdemo start service.host=127.0.0.1 service.port=8090 workspace.root=.demo2
```

Use the same token in terminal B. Both the CLI and HTTP calls return `Hello, Flow!`.

```sh
export FLOWLLM_URL=http://127.0.0.1:8090
export FLOWLLM_TOKEN='<token>'
flowdemo greet name=Flow language=en
curl -H "Authorization: Bearer $FLOWLLM_TOKEN" --json '{"name":"Flow","language":"en"}' "$FLOWLLM_URL/jobs/greet"
```

For MCP, connect to `http://127.0.0.1:8090/mcp` with the same Bearer token and call `greet` with `{"name":"Flow","language":"en"}`. The Python MCP example in step 3 reads the environment variables above.

When finished, run `flowdemo daemon stop workspace.root=.demo2` in the launch directory and `unset FLOWLLM_URL FLOWLLM_TOKEN` in terminal B.

</details>

### Choose which interfaces expose `greet`

| Goal | Terminal A · Start | Result |
| --- | --- | --- |
| Let the local public role call only `greet` | `flowdemo start 'access.roles.public.jobs={"greet":{}}'` | Anonymous callers can only call `greet` |
| Limit the MCP tool list | `flowdemo start jobs.languages.exposure=http` | MCP lists only `greet`. CLI and HTTP can still call `languages` |
| Change the MCP path | `flowdemo start service.mcp.path=/tools` | Connect your MCP client to `http://127.0.0.1:8080/tools` |
| Prefix MCP tool names | `flowdemo start service.mcp.prefix=demo_` | Call `demo_greet` in MCP and `greet` in CLI and HTTP |
| Disable MCP | `flowdemo start service.mcp.enabled=false` | CLI and HTTP can still call `greet` |

<details>
<summary>Save settings in YAML and override the port on the command line</summary>

Save the following as `app.yaml` in the repository root. Run both terminals from that directory.

```yaml
workspace: {root: .demo2}
service:
  port: 8090
  mcp:
    prefix: demo_
jobs:
  languages: {exposure: http}
```

| Goal | Terminal A · Start | Terminal B · Call |
| --- | --- | --- |
| Share one configuration file | `flowdemo start --config app.yaml` | `flowdemo greet --config app.yaml name=Flow` |
| Override the port for one run | `flowdemo start --config app.yaml service.port=8091` | `FLOWLLM_URL=http://127.0.0.1:8091 flowdemo greet --config app.yaml name=Flow` |

At startup, command-line options override YAML settings. For client calls, `FLOWLLM_URL` overrides the address in the file. Run `flowdemo daemon stop --config app.yaml` to stop the service in this workspace. [More configuration options](../reference/02-configuration.md)

</details>

## 3. Call `greet` in terminal B

<!-- example run -->

```sh
flowdemo greet name=Flow
```

The [`answer` field](../reference/01-api.md#response-fields) contains `Hello, Flow!`. Both arguments are optional. `name` defaults to `flowllm` and `language` defaults to `en`. Use `zh` for Chinese.

| Goal | Command | `answer` or file contents |
| --- | --- | --- |
| Use both defaults | `flowdemo greet` | `Hello, flowllm!` |
| Change only the language | `flowdemo greet language=zh` | `你好，flowllm！` |
| Select English explicitly | `flowdemo greet name=Flow language=en` | `Hello, Flow!` |
| Greet someone in Chinese | `flowdemo greet name=Flow language=zh` | `你好，Flow！` |
| Pass a name with spaces | `flowdemo greet 'name=Flow User'` | `Hello, Flow User!` |
| Pass digits as a name | `flowdemo greet 'name="123"'` | `Hello, 123!` |
| Save the greeting | `flowdemo greet name=Flow --output greeting.txt` | The file contains `Hello, Flow!` and `answer` returns `greeting.txt` |
| Run once without a service | `flowdemo run greet name=Flow language=en` | `Hello, Flow!` |
| Run locally and save the result | `flowdemo run greet name=Flow --output greeting.txt` | Writes `greeting.txt` and exits |

The CLI first tries to parse the value after `=` as JSON. Keep the double quotes around a numeric name to pass it as text. The name must be nonempty. With the default settings, run `flowdemo help name=greet` to inspect the arguments or `flowdemo languages` to list the available languages.

### Four ways to call the app

With `language` set to `en`, the CLI and HTTP examples return `Hello, Flow!` in the JSON `answer` field. The MCP and Python SDK examples print the greeting directly.

These examples use the defaults from step 2. CLI, HTTP and MCP connect to the service in terminal A.

#### CLI

```sh
flowdemo greet name=Flow language=en
```

#### HTTP

If authentication is enabled, add `-H "Authorization: Bearer $FLOWLLM_TOKEN"` to `curl`.

```sh
curl --json '{"name":"Flow","language":"en"}' \
  "${FLOWLLM_URL:-http://127.0.0.1:8080}/jobs/greet"
```

#### MCP

Call `greet` over Streamable HTTP. In an existing MCP client, pass `{"name":"Flow","language":"en"}` as the tool arguments.

```python
import asyncio
import os
from fastmcp import Client

async def main():
    url = os.getenv("FLOWLLM_URL") or "http://127.0.0.1:8080"
    token = os.getenv("FLOWLLM_TOKEN") or None
    async with Client(url.rstrip("/") + "/mcp", auth=token) as client:
        result = await client.call_tool("greet", {"name": "Flow", "language": "en"})
        print(result.structured_content["answer"])

asyncio.run(main())
```

#### Python SDK

Call the app in process without a server or token.

```python
import asyncio
from flowdemo import FlowDemo

async def main():
    async with FlowDemo() as app:
        result = await app.call("greet", name="Flow", language="en")
        print(result.answer)

asyncio.run(main())
```

[API details and more examples](../reference/01-api.md) · [Startup options and authentication](../operations/01-deployment.md)

### Generate an agent skill

With the service running, use terminal B to save a guide. Copy the `skills/flowdemo/` folder to your agent’s skills directory and give it CLI or MCP access.

```sh
flowdemo build_skill language=en --output skills/flowdemo/SKILL.md
```

> Use FlowDemo to list supported languages, then greet Flow in English.

The guide lists CLI commands and MCP tools visible to the caller. The agent can call `languages` and then `greet` to get `Hello, Flow!`. [Connect an agent](04-agent.md)

### Check status and stop

Run these from the service launch directory. Repeat `workspace.root=…` if you changed the workspace.

```sh
flowdemo daemon status
flowdemo daemon stop
```

[Build your first app](02-first-app.md) · [Generate a skill](03-skill.md) · [Documentation](../index.md)
