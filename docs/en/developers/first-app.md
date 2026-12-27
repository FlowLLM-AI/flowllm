# Build your first app

[中文](../../zh/developers/first-app.md)

Use [FlowDemo](../../../flowdemo/) as a working project. [Install it](../start/quickstart.md), run a greeting, then follow these three files to build your own application.

## Define the request and behavior

[The greeting module](../../../flowdemo/flowdemo/greetings.py) declares the input fields once. Each request gets a new Step. Both steps use the same Greeter in this application.

```python
class GreetRequest(Request):
    name: str = Field(default="flowllm", min_length=1)
    language: Literal["en", "zh"] = "en"


@register("greet_step")
class GreetStep(BaseStep):
    input_model = GreetRequest
    greeter = Ref(Greeter)

    async def execute(self, ctx):
        return self.greeter.greet(ctx.request.name, ctx.request.language)
```

`GreetRequest` rejects unknown fields, empty names and unsupported languages. `input_model` drives validation, CLI help and MCP discovery. `execute` returns the answer.

## Declare the application

The [entry point](../../../flowdemo/flowdemo/application.py) selects implementation modules with `backends`. The loader collects the classes declared and decorated in each module. `__all__` controls ordinary Python exports. Import `Application` from `reme.app`. Point the console script at `flowdemo:FlowDemo.cli`.

```python
class FlowDemo(Application):
    app_name = "flowdemo"
    version = __version__
    logo = "FlowDemo"
    defaults = "flowdemo:default.yaml"
    web_assets = "flowdemo:static"
    backends = (greetings,)
```

## Configure jobs

The [application defaults](../../../flowdemo/flowdemo/default.yaml) select a backend for each instance. `Ref(Greeter)` automatically selects the default instance.

```yaml
# Both jobs use the same local Greeter instance named default.
components:
  greeter:
    default:
      backend: local

jobs:
  greet:
    description: Greet a person by name in English or Chinese.
    description_zh: 按姓名用中文或英文问候用户。
    steps:
      - backend: greet_step
  languages:
    description: List the language codes accepted by greet.
    description_zh: 列出 greet 支持的语言代码。
    steps:
      - backend: languages_step
```

Set `expose: false` to keep a job available only internally. With `expose: true`, CLI, HTTP and MCP use the same request model.

## Run the app

After changing code or settings, stop the service with `flowdemo daemon stop` and run `flowdemo start` again in terminal A. In terminal B, try the default local service. Set `FLOWDEMO_TOKEN` first if you [enabled authentication](../guide/deployment.md).

```sh
flowdemo help name=greet
flowdemo greet name=Flow
curl --json '{"name":"Flow"}' "${FLOWDEMO_URL:-http://127.0.0.1:8080}/jobs/greet"
```

If authentication is enabled, add `-H "Authorization: Bearer $FLOWDEMO_TOKEN"` to `curl`. Both greeting calls return `Hello, Flow!`. Try the [MCP and Python SDK examples](../reference/interfaces.md), then stop the service with `flowdemo daemon stop`.

## Start your own app from FlowDemo

Use the same `reme-ai` dependency in your own package.

1. Create a project directory called `myapp/`. Copy `pyproject.toml`, `README.md` and the inner `flowdemo/` package from [FlowDemo](../../../flowdemo/) into it. Rename the inner package to `myapp/`.
2. Replace `flowdemo` with `myapp` and `FlowDemo` with `MyApp` in `pyproject.toml`, `myapp/application.py` and `myapp/__init__.py`. The CLI entry is `myapp:MyApp.cli`. Set the version in `myapp/_version.py`, the logo on `MyApp` and defaults in `myapp/default.yaml`. The new app name selects `MYAPP_TOKEN`, `MYAPP_URL` and the `myapp.plugins` entry point group.
3. Run these commands in the new project directory containing `pyproject.toml`.

```sh
pip install -e .
myapp start
```

In terminal B, enter the same `myapp/` project directory, check the new app and stop it.

```sh
myapp greet name=Flow language=en
myapp daemon stop
```

Once you see `Hello, Flow!`, write your own components and steps in `myapp/greetings.py` and assemble jobs in `myapp/default.yaml`.

Next → [Write an agent Skill](../guide/skill.md) · [Documentation](../index.md)
