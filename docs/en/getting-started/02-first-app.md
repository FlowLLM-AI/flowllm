# Build your first app

[中文](../../zh/getting-started/02-first-app.md)

[FlowDemo](../../../flowdemo/README.md) is a small Python application. It can list supported languages and greet a person in either language. [Install it](01-quickstart.md), then try both jobs.

```sh
flowdemo start job=languages
flowdemo start job=greet name=Flow language=zh
```

The first job returns `["en", "zh"]` and the second returns `"你好，Flow！"` in `answer`.

## 1. Write the application logic

In [greetings.py](../../../flowdemo/flowdemo/greetings.py), `Greeter` holds the greetings. `GreetStep` and `LanguagesStep` use the same component through `Ref(Greeter)`.

```python
from typing import ClassVar, Literal

from pydantic import Field

from flowllm import BaseComponent, BaseStep, Ref, Request


class Greeter(BaseComponent):
    component_type = "greeter"
    templates: ClassVar = {"en": "Hello, {name}!", "zh": "你好，{name}！"}

    def greet(self, name: str, language: str = "en") -> str:
        return self.templates[language].format(name=name)


class GreetRequest(Request):
    name: str = Field(default="flowllm", min_length=1)
    language: Literal["en", "zh"] = "en"


class GreetStep(BaseStep):
    input_model = GreetRequest
    greeter = Ref(Greeter)

    async def execute(self):
        ctx = self.context
        ctx.response.answer = self.greeter.greet(ctx.request.name, ctx.request.language)


class LanguagesStep(BaseStep):
    greeter = Ref(Greeter)

    async def execute(self):
        self.context.response.answer = list(self.greeter.templates)
```

`GreetRequest` supplies defaults, trims whitespace and rejects empty names or unsupported language codes. FlowLLM uses these fields in `help`, MCP discovery and the generated agent guide.

## 2. Register the application

[`__init__.py`](../../../flowdemo/flowdemo/__init__.py) connects Python classes to the names used in the configuration.

```python
from flowllm import Application, AppSpec, run_cli

from ._version import __version__
from .greetings import Greeter, GreetStep, LanguagesStep

__all__ = ["FlowDemo", "__version__", "main"]


def register(registry):
    registry.register("greeter", "local", Greeter)
    registry.register("step", "greet_step", GreetStep)
    registry.register("step", "languages_step", LanguagesStep)


class FlowDemo(Application):
    spec = AppSpec("flowdemo", __version__, "flowdemo:default.yaml", register)


def main():
    run_cli(FlowDemo)
```

`AppSpec` gives the app its name, [version](../../../flowdemo/flowdemo/_version.py), default configuration and registration function. Define `FlowDemo` at module level so the service worker can import it. [pyproject.toml](../../../flowdemo/pyproject.toml) installs `flowdemo` as a command and packages the YAML file.

## 3. Publish both jobs

[default.yaml](../../../flowdemo/flowdemo/default.yaml) creates one `greeter` instance named `default`. Each job selects a step and passes it the same instance.

```yaml
skill:
  examples:
    greet: {name: Flow}

components:
  greeter:
    default: {backend: local}

service:
  mcp:
    jobs: [greet, languages]

jobs:
  greet:
    description: Greet a person by name in English or Chinese.
    description_zh: 按姓名用中文或英文问候用户。
    enable_serve: true
    steps: [{backend: greet_step, greeter: default}]
  languages:
    description: List the language codes accepted by greet.
    description_zh: 列出 greet 支持的语言代码。
    enable_serve: true
    steps: [{backend: languages_step, greeter: default}]
```

`enable_serve` makes a job available over HTTP and the remote CLI. `service.mcp.jobs` selects which jobs to expose as MCP tools. The `skill.examples` entry supplies sample arguments for the generated guide.

## 4. Run the app

Run `flowdemo start` in one terminal. In another, call the running app.

```sh
flowdemo help name=greet
flowdemo greet name=Flow
curl --json '{"name":"Flow"}' http://127.0.0.1:8080/greet
```

Both greeting calls return `Hello, Flow!`. Try the [MCP and Python SDK examples](../reference/01-api.md), then stop the service with `flowdemo daemon stop`.

Next → [Generate an agent skill](03-skill.md) · [Documentation](../index.md)
