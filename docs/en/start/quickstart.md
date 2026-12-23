# Install and run

[中文](../../zh/start/quickstart.md)

Use two terminals on Linux or macOS with the same Python 3.11+ environment. You’ll start a local service and send it a greeting request. No model or API key is required.

## 1. Install FlowLLM and FlowDemo

Run these commands in terminal A. The `-e` flag installs both packages in editable mode. Restart the service to pick up changes to the Python source.

<!-- example setup -->

```sh
git clone https://github.com/FlowLLM-AI/flowllm.git
cd flowllm
pip install -e . -e ./flowdemo
```

<details>
<summary>Virtual environments, uv and installation options</summary>

Once you’re in the repository root, you can replace the last line with any one of these commands.

| Goal | Install command | What changes |
| --- | --- | --- |
| Choose a Python interpreter | `python -m pip install -e . -e ./flowdemo` | Uses the pip that belongs to the current `python` |
| Create a virtual environment | `python3 -m venv .venv && source .venv/bin/activate && pip install -e . -e ./flowdemo` | In terminal B, run `source .venv/bin/activate` from the repository root too |
| Use uv | `uv pip install -e . -e ./flowdemo` | Installs into your active virtual environment with uv |
| Install a regular copy | `pip install . ./flowdemo` | Reinstall after changing the source |
| Develop and test | `pip install -e '.[dev]' -e ./flowdemo` | Includes testing, type checking and formatting tools |

</details>

## 2. Start FlowDemo in terminal A

<!-- example start -->

```sh
flowdemo start
```

Leave terminal A running. By default, FlowDemo listens on `http://127.0.0.1:8080`, accepts local calls without a token and stores its state in `.flowdemo/` under the launch directory.

<details>
<summary>Ports, workspaces, authentication and YAML</summary>

**Change the address, workspace or token**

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

For the token examples, run `openssl rand -hex 32` once and replace both `<token>` placeholders with the same value. The last row changes the variable name on the server only. The client still reads `FLOWLLM_TOKEN`. Access from another machine requires authentication. See [deployment and authentication](../guide/deployment.md).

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

For MCP, connect to `http://127.0.0.1:8090/mcp` with the same Bearer token and call `greet` with `{"name":"Flow","language":"en"}`. The Python MCP example in the [API reference](../reference/interfaces.md#mcp) reads the environment variables above.

When finished, run `flowdemo daemon stop workspace.root=.demo2` in the launch directory and `unset FLOWLLM_URL FLOWLLM_TOKEN` in terminal B.

</details>

**Choose which interfaces expose `greet`**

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

At startup, command-line options override YAML settings. For client calls, `FLOWLLM_URL` overrides the address in the file. Run `flowdemo daemon stop --config app.yaml` to stop the service in this workspace. [More configuration options](../reference/configuration.md)

</details>

</details>

## 3. Call `greet` in terminal B

<!-- example run -->

```sh
flowdemo greet name=Flow
```

The [`answer` field](../reference/interfaces.md#response-fields) contains `Hello, Flow!`. Both arguments are optional. `name` defaults to `flowllm` and `language` defaults to `en`. Use `zh` for Chinese.

<details>
<summary>Names, languages and saving the result</summary>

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

</details>

### What to try next

[FlowDemo](../../../flowdemo/README.md) shows the same call over CLI, HTTP, MCP and Python. You can also [try the web page](web.md). To [connect an agent](../guide/agents.md), export the available commands from terminal B.

```sh
flowdemo build_skill language=en --output skills/flowdemo/SKILL.md
```

### Check status and stop

Run these from the service launch directory. Repeat `workspace.root=…` if you changed the workspace.

```sh
flowdemo daemon status
flowdemo daemon stop
```

[Build your first app](../developers/first-app.md) · [Generate a skill](../guide/skill.md) · [Documentation](../index.md)
