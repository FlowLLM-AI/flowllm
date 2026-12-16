# Steps and components

[中文](../../zh/guides/01-steps.md)

## 1. Share a component across jobs

In [FlowDemo](../getting-started/02-first-app.md), `GreetStep` and `LanguagesStep` both declare `greeter = Ref(Greeter)`. The [component definition](../../../flowdemo/flowdemo/greetings.py) registers `Greeter` under the component type `greeter` and backend `local`.

```yaml
components:
  greeter:
    default: {backend: local}
```

Both jobs select `greeter: default` in [default.yaml](../../../flowdemo/flowdemo/default.yaml). FlowLLM starts the component once per app instance. Each job call gets a fresh context shared by all its steps.

## 2. Pass data between steps

`welcome` normalizes each name before passing it to the shared `Greeter`.

![Normalize turns ada into Ada and lin into Lin in separate contexts. Each Welcome step reads its own value and calls the shared Greeter.](../../figure/steps.svg)

Add these steps to [greetings.py](../../../flowdemo/flowdemo/greetings.py) and include `Normalize` and `Welcome` in `__all__`.

```python
@register("normalize")
class Normalize(BaseStep):
    async def execute(self):
        ctx = self.context
        ctx.values["person"] = ctx.arguments["name"].strip().title()

@register("welcome")
class Welcome(BaseStep):
    greeter = Ref(Greeter)

    async def execute(self):
        ctx = self.context
        ctx.response.answer = self.greeter.greet(ctx.values["person"])
```

Use `@register("welcome", "greet_user")` to give one implementation two names. Names must be unique within a type. If any name conflicts, the registry rejects the entire declaration.

A multi-step job declares its inputs once in the configuration. Merge `welcome` into the existing `jobs` section and keep the `greeter` component.

```yaml
jobs:
  welcome:
    enable_serve: true
    parameters:
      properties:
        name: {type: string, minLength: 1}
      required: [name]
    steps:
      - {backend: normalize}
      - {backend: welcome, greeter: default}
```

Run `flowdemo start` in terminal A with the updated application. Run `flowdemo welcome name=ada` in terminal B and expect `Hello, Ada!`. For MCP, also add `welcome` to FlowDemo’s `service.mcp.jobs`. Each step gets its own copy of ordinary settings such as lists and dictionaries. Use `ctx.values` for intermediate results. Components injected through `Ref` stay shared.

All steps in a call share one `ctx.request`. With YAML `parameters` it is a dictionary, so use `ctx.request["name"]`. If any step declares `input_model`, omit `parameters` and use attributes such as `ctx.request.name`. Other steps may omit the model or declare the same class. Conflicting declarations fail during setup.

| Context field | Purpose |
| --- | --- |
| `request` / `arguments` | Validated model or dictionary and a read-only mapping of top-level arguments |
| `values` | Intermediate values shared within this call |
| `response.answer` | Result returned to the caller |
| `caller` / `execution` | Caller identity and execution details |
| `logger` / `cancelled` | Application logger and cancellation signal |
| `await ctx.emit(value)` | Send one item to a streaming job |

Import `FlowError` from `flowllm` and raise `FlowError("invalid_request", "name")` for an expected error. You can also call `ctx.response.fail(error)`. The framework skips the remaining steps after the current one finishes.

When the instance name depends on the request, `ctx.app.graph.names("greeter")` lists configured and borrowed instances without starting them. Check the caller's access to the requested name before using `await ctx.app.graph.get("greeter", name)` to start and retrieve the instance.

## 3. Declare dependencies between components

Declare component dependencies with `bind()` in the constructor. Access them after dependency startup.

```python
@register("local")
class Reporter(BaseComponent):
    component_type = "reporter"

    def __init__(self, *, greeter, **settings):
        super().__init__(**settings)
        self.greeter = self.bind(greeter, Greeter)
```

After adding `Reporter` to `__all__`, set `greeter: default` in its instance configuration to refer to the greeting component. Open connections in `_start()` and release them in `_close()`. Cleanup must also handle a partial startup. You can omit the instance name only for dependencies marked `optional=True`.

[Jobs and scheduling](02-jobs.md) · [Dependency resolution](../../../flowllm/core/graph.py) · [Documentation](../index.md)
