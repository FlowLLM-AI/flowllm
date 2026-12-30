# Install and run

[中文](../../zh/start/quickstart.md)

Choose one route. Use two terminals in the same Python 3.11+ environment on Linux or macOS. Neither service needs a model or API key for these examples.

## Run FlowLLM from PyPI

Use this route to run the reference application. You get the Machine plugin and the built-in jobs. FlowDemo and News are separate examples from the source tree.

In terminal A, install the package and leave the service running.

<!-- example release -->

```sh
pip install flowllm
flowllm start
```

In terminal B, use the same directory and Python environment. The default address is `http://127.0.0.1:8080`.

<!-- example verify -->

```sh
flowllm health_check --json
flowllm version
flowllm help
```

Check `answer.ready` for `true`, then check the version and the list of public jobs. The default service publishes `health_check`, `version` and `help`. Host metrics stay private.

Stop the service in terminal B before reusing port 8080.

<!-- example stop -->

```sh
flowllm daemon stop
```

To inspect local memory usage, follow [Read host metrics](../guide/machine.md). If you installed from PyPI, you can skip the remaining FlowDemo steps.

## Install from source and try FlowDemo

Choose this route to edit the app or try the examples. It is independent of the PyPI route. In terminal A, install both the reference app (`.`) and the example project (`./examples`) in a fresh environment. The example adds the `flowdemo` command and the optional News plugin.

FlowDemo uses the same `flowllm` package and API as other applications. For tests and development tools, see the [development setup](../../../CONTRIBUTING.md).

<!-- example setup -->

```sh
git clone https://github.com/FlowLLM-AI/flowllm.git
cd flowllm
pip install -e . -e ./examples
```

<details>
<summary>Virtual environments and installation options</summary>

Choose one command to run from the repository root. Each installs both packages from this checkout.

| Goal | Install command | What changes |
| --- | --- | --- |
| Edit just the example | `pip install . -e ./examples` | Installs FlowDemo and its optional News plugin in editable mode |
| Create a virtual environment | `python3 -m venv .venv && source .venv/bin/activate && pip install -e . -e ./examples` | In terminal B, run `source .venv/bin/activate` from the repository root too |
| Install a regular copy | `pip install . ./examples` | Reinstall after changing the source |
| Develop and test | `pip install -e '.[dev]' -e ./examples` | Includes testing, type checking and formatting tools |

</details>

## Start FlowDemo in terminal A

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
| Use another port if 8080 is busy | `flowdemo start service.port=8090` | `FLOWDEMO_URL=http://127.0.0.1:8090 flowdemo greet name=Flow` |
| Run a second instance alongside the first | `flowdemo start workspace.root=.demo2 service.port=8091` | `FLOWDEMO_URL=http://127.0.0.1:8091 flowdemo greet name=Flow` |
| Require a token | `FLOWDEMO_TOKEN='<token>' flowdemo start` | `FLOWDEMO_TOKEN='<token>' flowdemo greet name=Flow` |
| Choose a different server token variable | `DEMO_TOKEN='<token>' flowdemo start service.token_env=DEMO_TOKEN` | `FLOWDEMO_TOKEN='<token>' flowdemo greet name=Flow` |

Set `FLOWDEMO_URL` to the service root without `/jobs/greet` or `/mcp`. A variable before a command applies only to that call. To keep using port 8090, run `export FLOWDEMO_URL=http://127.0.0.1:8090` in terminal B. Run `unset FLOWDEMO_URL` to restore the default.

For the token examples, run `openssl rand -hex 32` once and replace both `<token>` placeholders with the same value. The last row changes the variable name on the server only. The client still reads `FLOWDEMO_TOKEN`. Access from another machine requires authentication. See [deployment and authentication](../guide/deployment.md).

<details>
<summary>Combine a custom port, a separate workspace and authentication</summary>

Start the service in its own workspace in terminal A.

```sh
FLOWDEMO_TOKEN='<token>' flowdemo start service.host=127.0.0.1 service.port=8090 workspace.root=.demo2
```

Use the same token in terminal B. The CLI prints `Hello, Flow!`. The HTTP response carries the same text in `answer`.

```sh
export FLOWDEMO_URL=http://127.0.0.1:8090
export FLOWDEMO_TOKEN='<token>'
flowdemo greet name=Flow language=en
curl -H "Authorization: Bearer $FLOWDEMO_TOKEN" --json '{"name":"Flow","language":"en"}' "$FLOWDEMO_URL/jobs/greet"
```

For MCP, connect to `http://127.0.0.1:8090/mcp` with the same Bearer token and call `greet` with `{"name":"Flow","language":"en"}`. The Python MCP example in the [API reference](../reference/interfaces.md#mcp) reads the environment variables above.

When finished, run `flowdemo daemon stop workspace.root=.demo2` in the launch directory and `unset FLOWDEMO_URL FLOWDEMO_TOKEN` in terminal B.

</details>

**Change job visibility and MCP tool names**

| Goal | Terminal A · Start | Result |
| --- | --- | --- |
| Preview settings offline | `flowdemo config check` | Validate the configuration without opening a port |
| Hide a job | `flowdemo start jobs.languages.expose=false` | Both CLI modes, HTTP and MCP omit `languages`. The SDK can still call it |
| Change the MCP path | `flowdemo start service.mcp.path=/tools` | Connect your MCP client to `http://127.0.0.1:8080/tools` |
| Prefix MCP tool names | `flowdemo start service.mcp.prefix=demo_` | Call `demo_greet` in MCP and `greet` in CLI and HTTP |
| Disable MCP | `flowdemo start service.mcp.enabled=false` | CLI and HTTP can still call `greet` |

<details>
<summary>Save settings in YAML and override the port on the command line</summary>

Save the following as `app.yaml` in the repository root. Run both terminals from that directory.

```yaml
extends:
  - default
workspace:
  root: .demo2
service:
  port: 8090
  mcp:
    prefix: demo_
jobs:
  languages:
    expose: false
```

| Goal | Terminal A · Start | Terminal B · Call |
| --- | --- | --- |
| Use a configuration file | `flowdemo start config=app.yaml` | `flowdemo greet --url http://127.0.0.1:8090 name=Flow` |
| Override the port | `flowdemo start config=app.yaml service.port=8091` | `FLOWDEMO_URL=http://127.0.0.1:8091 flowdemo greet name=Flow` |

The CLI overrides YAML during startup. For remote calls `--url` takes priority over `FLOWDEMO_URL`. Run `flowdemo daemon stop config=app.yaml` from the launch directory. [More options](../reference/configuration.md)

</details>

</details>

## Call `greet` in terminal B

Open terminal B in the cloned `flowllm/` directory. Use the environment from terminal A.

<!-- example run -->

```sh
flowdemo greet name=Flow
```

The CLI prints `Hello, Flow!`. Add `--json` for [all response fields](../reference/interfaces.md#response-fields). Both parameters are optional. `name` defaults to `flowllm` and `language` to `en`. You can also choose `zh`.

<details>
<summary>Names, languages and saving the result</summary>

| Goal | Command | `answer` or file contents |
| --- | --- | --- |
| Use both defaults | `flowdemo greet` | `Hello, flowllm!` |
| Pass a name with spaces | `flowdemo greet 'name=Flow User'` | `Hello, Flow User!` |
| Pass digits as a name | `flowdemo greet 'name="123"'` | `Hello, 123!` |
| Save the greeting | `flowdemo greet name=Flow --output greeting.txt` | The file contains `Hello, Flow!` |
| Run once without a service | `flowdemo run greet name=Flow language=en` | `Hello, Flow!` |

The CLI first tries to parse the value after `=` as JSON. Keep the double quotes around a numeric name to pass it as text. The name must be nonempty. With the default settings, run `flowdemo help name=greet` to inspect the arguments or `flowdemo languages` to list the available languages.

</details>

### What to try next

[FlowDemo](../../../examples/README.md) shows the same call over CLI, HTTP, MCP and Python. You can also [try the web page](web.md). Before you [connect an agent](../guide/agents.md), inspect the live schema in terminal B.

```sh
flowdemo help name=greet
```

### Check status and stop

Run these from the service launch directory. Repeat `workspace.root=…` if you changed the workspace.

```sh
flowdemo daemon status
flowdemo daemon stop
```

[Build your first app](../developers/first-app.md) · [Write a Skill](../guide/skill.md)

## Docker

Run Docker Compose from the repository root. Start the reference app with Machine. The container builds only FlowLLM. To try the greeting demo, use the source installation above.

```sh
export FLOWLLM_TOKEN="$(openssl rand -hex 32)"
docker compose up --build --wait
docker compose exec flowllm flowllm version
```

The version comes from the running container. `machine_status` stays private. The named volume retains `/app/.flowllm` across restarts.

[docker-compose.yml](../../../docker-compose.yml) publishes only on `127.0.0.1:8080`. If the port is busy, change `FLOWLLM_PUBLISHED_PORT` in `.env` using [example.env](../../../example.env). Host clients use that port in `FLOWLLM_URL` and the same `FLOWLLM_TOKEN` as the service. In the original shell, run `docker compose down` to stop the service and keep the data.
