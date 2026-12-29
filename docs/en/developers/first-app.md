# Build your first app

[中文](../../zh/developers/first-app.md)

Use [FlowDemo](../../../examples/) as a working project. [Install it](../start/quickstart.md#install-from-source-and-try-flowdemo), run a greeting, then follow these files to build your own application.

## Define the request and behavior

Declare the input once in [schema/greet.py](../../../examples/flowdemo/plugins/greeting/schema/greet.py). The same fields drive validation, CLI help and MCP discovery.

```python
"""Validate the greeting inputs."""

from typing import Literal

from pydantic import Field

from flowllm import Request


class GreetRequest(Request):
    name: str = Field(default="flowllm", min_length=1)
    language: Literal["en", "zh"] = "en"
```

Each request creates a new [Step](../../../examples/flowdemo/plugins/greeting/steps/greetings.py). Both steps reference [BaseGreeter](../../../examples/flowdemo/plugins/greeting/components/greeter/base.py) and share one [LocalGreeter](../../../examples/flowdemo/plugins/greeting/components/greeter/local.py) instance.

```python
"""List the available languages and greet a person."""

from flowllm import BaseStep, JobContext, Ref, register

from ..components.greeter import BaseGreeter
from ..schema import GreetRequest


@register("greet_step")
class GreetStep(BaseStep):
    input_model = GreetRequest
    greeter = Ref(BaseGreeter)

    async def execute(self, ctx: JobContext[GreetRequest]) -> str:
        return self.greeter.greet(ctx.request.name, ctx.request.language)


@register("languages_step")
class LanguagesStep(BaseStep):
    greeter = Ref(BaseGreeter)

    async def execute(self, ctx: JobContext) -> list[str]:
        return self.greeter.languages()
```

## Declare the application

[FlowDemo](../../../examples/flowdemo/core/application.py) subclasses [FlowLLMApp](../../../flowllm/core/application.py) directly. Its console script points to `flowdemo:FlowDemo.cli`.

- `app_name` determines the workspace, environment prefix and plugin group. It also supplies the startup banner if you omit `logo`.
- `defaults` selects the application configuration. FlowLLM selects Machine and FlowDemo selects greetings. A new `app_name` without `defaults` uses only the framework defaults. Omit `app_name` to extend the same app and inherit its configuration.
- `web_assets` points to the files the optional web service serves.

```python
"""A bilingual greeting application built with FlowLLM."""

from flowllm import FlowLLMApp

from .._version import __version__


class FlowDemo(FlowLLMApp):
    app_name = "flowdemo"
    version = __version__
    logo = "FlowDemo"
    defaults = "flowdemo:builtin/config/default.yaml"
    web_assets = "flowdemo:static"
```

## Configure jobs

The [application defaults](../../../examples/flowdemo/builtin/config/default.yaml) select the Greeting plugin.

```yaml
plugins:
  - greeting
```

The [plugin manifest](../../../examples/flowdemo/plugins/greeting/plugin.yaml) lists the defining modules, selects the `local` backend and binds both jobs. `Ref(BaseGreeter)` uses the instance named `default`.

```yaml
backends:
  - components.greeter.local
  - steps.greetings

defaults:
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

1. Create a `myapp/` project directory. Copy `pyproject.toml`, `README.md` and the inner `flowdemo/` package from [FlowDemo](../../../examples/) into it. Rename the inner package to `myapp/`.
2. Remove the `flowllm.plugins` entry point group to avoid registering News twice in FlowLLM. For greetings alone, also delete `myapp/plugins/news/`, the application’s `news` entry and its News package-data line. Keep `greeting`.
3. Replace `flowdemo` with `myapp` and `FlowDemo` with `MyApp` in `pyproject.toml`, `myapp/core/application.py`, `myapp/core/__init__.py` and `myapp/__init__.py`. Check the imports and `__all__` in both initializers. Update `myapp/_version.py` and the title in `myapp/static/index.html`. The app name determines `MYAPP_TOKEN`, `MYAPP_URL` and the `myapp.plugins` entry point group.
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

To change the greeting, edit `components/`, `schema/` and `steps/` in `myapp/plugins/greeting/`. Assemble the jobs in its `plugin.yaml`.

Next → [Write an agent Skill](../guide/skill.md)
