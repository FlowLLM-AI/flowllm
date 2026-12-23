# Build your first app

[中文](../../zh/developers/first-app.md)

[FlowDemo](../../../flowdemo/README.md) is a small Python application. It can list supported languages and greet a person in either language. [Install it](../start/quickstart.md), run `flowdemo start` in terminal A and call both jobs from terminal B at the default `http://127.0.0.1:8080`.

```sh
flowdemo languages
flowdemo greet name=Flow language=en
```

The first job returns `["en", "zh"]` and the second returns `"Hello, Flow!"` in `answer`.

## Four steps to build an app

| Step | File | What FlowDemo does |
| --- | --- | --- |
| 1. Write a component | `greetings.py` | Store greeting templates in `Greeter` under the backend name `local` |
| 2. Write a step | `greetings.py` | Handle one request with `GreetStep` under the name `greet_step` |
| 3. Define the app | `__init__.py` | Extend `Application` and select the module and configuration file |
| 4. Assemble a job | `default.yaml` | Run `greet_step` with the `default` component instance in the `greet` job |

## Steps 1 and 2 · Write a component and a step

In [greetings.py](../../../flowdemo/flowdemo/greetings.py), `Greeter` holds the greetings. `GreetStep` and `LanguagesStep` use the same component through `Ref(Greeter)`.

```python
from typing import ClassVar, Literal

from pydantic import Field

from flowllm import BaseComponent, BaseStep, Ref, Request, register

__all__ = ["GreetStep", "Greeter", "LanguagesStep"]


@register("local")
class Greeter(BaseComponent):
    component_type = "greeter"
    templates: ClassVar = {"en": "Hello, {name}!", "zh": "你好，{name}！"}

    def greet(self, name: str, language: str = "en") -> str:
        return self.templates[language].format(name=name)


class GreetRequest(Request):
    name: str = Field(default="flowllm", min_length=1)
    language: Literal["en", "zh"] = "en"


@register("greet_step")
class GreetStep(BaseStep):
    input_model = GreetRequest
    output_model = str
    greeter = Ref(Greeter)

    async def execute(self, ctx):
        ctx.response.answer = self.greeter.greet(ctx.request.name, ctx.request.language)


@register("languages_step")
class LanguagesStep(BaseStep):
    output_model = list[str]
    greeter = Ref(Greeter)

    async def execute(self, ctx):
        ctx.response.answer = list(self.greeter.templates)
```

`GreetRequest` supplies defaults, trims whitespace and rejects empty names or unsupported language codes. FlowLLM uses these fields in `help`, MCP discovery and the generated agent guide.

## Step 3 · Define the app

`@register("local")` gives `Greeter` a backend name. Its `component_type` sets the component category. Steps get their category from `BaseStep`. The [entry point](../../../flowdemo/flowdemo/__init__.py) selects Python modules with `modules`.

```python
from flowllm import Application, AppSpec, run_cli

from . import greetings
from ._version import __version__

__all__ = ["FlowDemo", "__version__", "main"]


class FlowDemo(Application):
    spec = AppSpec("flowdemo", __version__, "flowdemo:default.yaml", web_assets="flowdemo:static")
    modules = (greetings,)


def main():
    run_cli(FlowDemo)
```

`AppSpec` gives the app its name, [version](../../../flowdemo/flowdemo/_version.py) and default configuration. Define `FlowDemo` at module level so the service worker can import it. [pyproject.toml](../../../flowdemo/pyproject.toml) installs `flowdemo` as a command and packages the YAML file.

During assembly, FlowLLM loads built-ins and selects decorated classes exported through `__all__` in each module. For a larger app, use `from . import components, steps` and `modules = (components, steps)`. Export the classes from each package’s `__init__.py`. To add a step, decorate it, export it from that package and reference its name in YAML.

## Step 4 · Assemble jobs in YAML

[default.yaml](../../../flowdemo/flowdemo/default.yaml) creates one `greeter` instance named `default`. Each job selects a step and passes it the same instance.

```yaml
skill:
  examples:
    greet: {name: Flow}

# Both jobs use the same local Greeter instance named default.
components:
  greeter:
    default: {backend: local}

service:
  web:
    role: viewer

access:
  roles:
    public:
      jobs: {version: {}, help: {}, health_check: {}, build_skill: {}, greet: {}, languages: {}}
    viewer:
      jobs: {greet: {}, languages: {}}

jobs:
  version: {exposure: http}
  help: {exposure: http}
  health_check: {exposure: http}
  build_skill: {exposure: http}
  greet:
    description: Greet a person by name in English or Chinese.
    description_zh: 按姓名用中文或英文问候用户。
    exposure: tool
    effect: read
    steps: [{backend: greet_step, refs: {greeter: default}}]
  languages:
    description: List the language codes accepted by greet.
    description_zh: 列出 greet 支持的语言代码。
    exposure: tool
    effect: read
    steps: [{backend: languages_step, refs: {greeter: default}}]
```

`exposure: tool` publishes a JSON job over HTTP and MCP. `access.roles.public.jobs` grants local anonymous access when the server has no tokens. `refs` selects shared components.

## Run the app

After changing code or settings, stop the service with `flowdemo daemon stop` and run `flowdemo start` again in terminal A. In terminal B, try the default local service. Set `FLOWLLM_TOKEN` first if you [enabled authentication](../guide/deployment.md).

```sh
flowdemo help name=greet
flowdemo greet name=Flow
curl --json '{"name":"Flow"}' "${FLOWLLM_URL:-http://127.0.0.1:8080}/jobs/greet"
```

If authentication is enabled, add `-H "Authorization: Bearer $FLOWLLM_TOKEN"` to `curl`. Both greeting calls return `Hello, Flow!`. Try the [MCP and Python SDK examples](../reference/interfaces.md), then stop the service with `flowdemo daemon stop`.

## Start your own app from FlowDemo

With FlowLLM installed, get your own command running before changing the business logic.

1. Create a project directory called `myapp/`. Copy `pyproject.toml`, `README.md` and the inner `flowdemo/` package from [FlowDemo](../../../flowdemo/) into it. Rename the inner package to `myapp/`.
2. In `pyproject.toml` and `myapp/__init__.py`, replace every `flowdemo` with `myapp` and rename `FlowDemo` to `MyApp`. The CLI entry point is now `myapp:main` and the configuration path is `myapp:default.yaml`.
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

Next → [Generate an agent skill](../guide/skill.md) · [Documentation](../index.md)
