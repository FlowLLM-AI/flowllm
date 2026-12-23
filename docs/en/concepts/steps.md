# Steps and components

[中文](../../zh/concepts/steps.md)

Each request gets its own steps and context. Shared components let many requests use the same client or data without sharing a caller’s input.

## 1. Share a component across jobs

In [FlowDemo](../developers/first-app.md), `GreetStep` and `LanguagesStep` both declare `greeter = Ref(Greeter)`. The [component definition](../../../flowdemo/flowdemo/greetings.py) registers `Greeter` under the component type `greeter` and backend `local`.

```yaml
components:
  greeter:
    default: {backend: local}
```

Both jobs select `refs: {greeter: default}` in [default.yaml](../../../flowdemo/flowdemo/default.yaml). FlowLLM starts the component once per app instance. Each job call gets a fresh context shared by all its steps.

## 2. Pass data between steps

`welcome` normalizes each name before passing it to the shared `Greeter`.

![Normalize turns ada into Ada and lin into Lin in separate contexts. Each Welcome step reads its own value and calls the shared Greeter.](../../figure/steps.svg)

Add these steps to [greetings.py](../../../flowdemo/flowdemo/greetings.py) and include `Normalize` and `Welcome` in `__all__`.

```python
@register("normalize")
class Normalize(BaseStep):
    async def execute(self, ctx):
        ctx.values["person"] = ctx.arguments["name"].strip().title()

@register("welcome")
class Welcome(BaseStep):
    greeter = Ref(Greeter)

    async def execute(self, ctx):
        ctx.response.answer = self.greeter.greet(ctx.values["person"])
```

Use `@register("welcome", "greet_user")` to give one implementation two names. Names must be unique within a type. If any name conflicts, the registry rejects the entire declaration.

A multi-step job declares its inputs once in the configuration. Merge `welcome` into the existing `jobs` section and keep the `greeter` component.

```yaml
jobs:
  welcome:
    exposure: tool
    effect: read
    parameters:
      properties:
        name: {type: string, minLength: 1}
      required: [name]
    steps:
      - {backend: normalize}
      - {backend: welcome, refs: {greeter: default}}
```

Add `welcome: {}` to `access.roles.public.jobs` in the application defaults. Restart the service and run `flowdemo welcome name=ada`. Expect `Hello, Ada!`.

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

Both components and steps declare dependencies with `Ref`. The plan checks names, types and cycles before startup, even for lazy components.

```python
from flowllm import Settings


class ReportSettings(Settings):
    title: str = "Summary"


@register("local")
class Reporter(BaseComponent):
    component_type = "reporter"
    settings_model = ReportSettings
    greeter = Ref(Greeter)
```

```yaml
components:
  greeter:
    default: {backend: local}
  reporter:
    default:
      backend: local
      refs: {greeter: default}
      settings: {title: Daily}
```

Read the title from `self.settings.title`. Use `ctx.settings` for application options, `ctx.request` for input and `ctx.values` for temporary values. The final JSON step may declare `output_model`. One step in a stream may declare `event_model`.
