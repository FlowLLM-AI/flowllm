# Build your first app

[中文](../../zh/developers/first-app.md)

Use [FlowDemo](../../../examples/) as a working project. [Install it](../start/quickstart.md#install-from-source-and-try-flowdemo), run a greeting, then follow these files to build your own application.

## Define the request and behavior

[The greeting module](../../../examples/flowdemo/core/steps/greetings.py) declares the input fields once. Each request gets a new Step. Both steps use the same [Greeter](../../../examples/flowdemo/core/components/greeter.py) in this application.

```python
from typing import Literal

from pydantic import Field

from flowllm import BaseStep, JobContext, Ref, Request, register

from ..components import Greeter


class GreetRequest(Request):
    name: str = Field(default="flowllm", min_length=1)
    language: Literal["en", "zh"] = "en"


@register("greet_step")
class GreetStep(BaseStep):
    input_model = GreetRequest
    greeter = Ref(Greeter)

    async def execute(self, ctx: JobContext[GreetRequest]):
        return self.greeter.greet(ctx.request.name, ctx.request.language)


@register("languages_step")
class LanguagesStep(BaseStep):
    greeter = Ref(Greeter)

    async def execute(self, ctx):
        return list(self.greeter.templates)
```

`GreetRequest` rejects unknown fields, empty names and unsupported languages. `input_model` drives validation, CLI help and MCP discovery. `execute` returns the answer.

## Declare the application

[FlowDemo](../../../examples/flowdemo/core/application.py) subclasses [FlowLLMApp](../../../flowllm/core/application.py) directly. Its console script points to `flowdemo:FlowDemo.cli`.

- `app_name` determines the workspace, environment prefix and plugin group. It also supplies the startup banner if you omit `logo`.
- `defaults` selects the application configuration. FlowLLM selects Machine and FlowDemo selects greetings. A new `app_name` without `defaults` uses only the framework defaults. Omit `app_name` to extend the same app and inherit its configuration.
- `backends` lists the modules that define the decorated classes. `__all__` controls ordinary Python exports.

```python
from flowllm import FlowLLMApp

from .._version import __version__
from .components import greeter
from .steps import greetings


class FlowDemo(FlowLLMApp):
    app_name = "flowdemo"
    version = __version__
    logo = "FlowDemo"
    defaults = "flowdemo:builtin/config/default.yaml"
    web_assets = "flowdemo:static"
    backends = (greeter, greetings)
```

## Configure jobs

The [application defaults](../../../examples/flowdemo/builtin/config/default.yaml) select a backend for each instance. `Ref(Greeter)` automatically selects the default instance.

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

Use the same `flowllm` dependency in your own package.

1. Create a project directory called `myapp/`. Copy `pyproject.toml`, `README.md` and the inner `flowdemo/` package from [FlowDemo](../../../examples/) into it. Rename the inner package to `myapp/`. For a greeting-only application, remove `myapp/plugins/`, both plugin entry point tables and the News package-data line.
2. If keeping News, remove the `flowllm.plugins` entry to avoid publishing the same plugin name twice. Replace `flowdemo` with `myapp` and `FlowDemo` with `MyApp` in `pyproject.toml`, `myapp/core/application.py`, `myapp/core/__init__.py`, `myapp/__init__.py`, `myapp/__init__.pyi` and `myapp/_exports.py`.
3. Check `from .application import MyApp` and `__all__` in `myapp/core/__init__.py`. The `myapp:MyApp.cli` entry point imports the class through that file. Update `myapp/_version.py`, the page title in `myapp/static/index.html` and the defaults in `myapp/builtin/config/default.yaml`. The app name selects `MYAPP_TOKEN`, `MYAPP_URL` and the `myapp.plugins` entry point group.
4. Run these commands in the new project directory containing `pyproject.toml`.

```sh
pip install -e .
myapp config check
myapp start
```

In terminal B, enter the same `myapp/` project directory, check the new app and stop it.

```sh
myapp greet name=Flow language=en
myapp daemon stop
```

Once you see `Hello, Flow!`, write your own components in `myapp/core/components/` and steps in `myapp/core/steps/` and assemble jobs in `myapp/builtin/config/default.yaml`.

Next → [Write an agent Skill](../guide/skill.md)
