# Steps and components

[中文](../../zh/guides/01-steps.md)

Use a component to share logic or clients across [steps](../getting-started/02-first-tool.md).

## 1. Share the greeting logic

In [FlowApp](../../flowapp/flowapp/__init__.py), replace `DemoStep` and `register`. `DemoRequest` now defines the inputs and defaults.

```python
from flowllm import BaseComponent, BaseStep, Ref, Request
from pydantic import Field

class Greeter(BaseComponent):
    component_type = "greeter"

    def greet(self, name: str) -> str:
        return f"Hello, {name}!"

class DemoRequest(Request):
    name: str = Field(default="flowllm", min_length=1)

class DemoStep(BaseStep):
    input_model = DemoRequest
    greeter = Ref(Greeter)

    async def execute(self):
        ctx = self.context
        ctx.response.answer = self.greeter.greet(ctx.request.name)

def register(registry):
    registry.register("greeter", "local", Greeter)
    registry.register("step", "demo_step", DemoStep)
```

Replace the entire `jobs` section of the [configuration](../../flowapp/flowapp/default.yaml) with the following block, removing the original `parameters`. Here `greeter` is the component type, `local` is the implementation, and `default` is the instance name.

```yaml
components:
  greeter:
    default: {backend: local}
jobs:
  demo:
    description: Greet a person by name.
    enable_serve: true
    steps:
      - {backend: demo_step, greeter: default}
```

`Ref(Greeter)` resolves `greeter: default` to a component instance. Each execution creates a new `DemoStep` that uses the same running component.

## 2. Pass data between steps

`welcome` normalizes each name before passing it to the shared `Greeter`.

![Normalize turns ada into Ada and lin into Lin in separate contexts. Each Welcome step reads its own value and calls the shared Greeter.](../../figure/steps.svg)

Define both steps in the same module as `Greeter`.

```python
class Normalize(BaseStep):
    async def execute(self):
        ctx = self.context
        ctx.values["person"] = ctx.arguments["name"].strip().title()

class Welcome(BaseStep):
    greeter = Ref(Greeter)

    async def execute(self):
        ctx = self.context
        ctx.response.answer = self.greeter.greet(ctx.values["person"])
```

Append to `register(registry)`.

```python
registry.register("step", "normalize", Normalize)
registry.register("step", "welcome", Welcome)
```

A multi-step job declares its inputs once in the configuration. Merge `welcome` into the existing `jobs` section and keep the `greeter` component.

```yaml
jobs:
  welcome:
    parameters:
      properties:
        name: {type: string, minLength: 1}
      required: [name]
    steps:
      - {backend: normalize}
      - {backend: welcome, greeter: default}
```

Run `flowapp start job=welcome name=ada` and expect `Hello, Ada!`. If a single step already declares `input_model`, omit `parameters` on that job.

| Context field | Purpose |
| --- | --- |
| `request` / `arguments` | Validated model or dictionary and a read-only mapping of top-level arguments |
| `values` | Intermediate values shared within this call |
| `response.answer` | Result returned to the caller |
| `caller` / `execution` | Caller identity and execution details |
| `logger` / `cancelled` | Application logger and cancellation signal |
| `await ctx.emit(value)` | Send one item to a streaming job |

Import `FlowError` from `flowllm` and raise `FlowError("invalid_request", "name")` for an expected error. You can also call `ctx.response.fail(error)`. The framework skips the remaining steps after the current one finishes.

## 3. Declare dependencies between components

Declare component dependencies with `bind()` in the constructor. Access them after dependency startup.

```python
class Reporter(BaseComponent):
    component_type = "reporter"

    def __init__(self, *, greeter, **settings):
        super().__init__(**settings)
        self.greeter = self.bind(greeter, Greeter)
```

After registering `Reporter`, set `greeter: default` in its instance configuration to refer to the greeting component. Open connections in `_start()` and release them in `_close()`. Cleanup must also handle a partial startup. You can omit the instance name only for dependencies marked `optional=True`.

[Jobs and scheduling](02-jobs.md) · [Dependency resolution](../../../flowllm/core/graph.py) · [Documentation](../index.md)
