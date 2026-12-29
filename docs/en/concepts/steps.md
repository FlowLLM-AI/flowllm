# Steps and components

[中文](../../zh/concepts/steps.md)

In [FlowDemo](../developers/first-app.md), `greet` and `languages` share one [Greeter](../../../examples/flowdemo/core/components/greeter.py). It holds two greeting templates. The caller’s name belongs to one request. Each invocation gets a new Step and context.

[News](../start/news.md) reuses a [SourceCounter](../../../examples/flowdemo/plugins/news/components/counter.py) in the same way. It builds a fresh tally for each call. Pass `["A","A"]` and then `["A"]`. The second call returns `{"A": 1}`.

## Share a component

Both Steps declare `greeter = Ref(Greeter)`. The [default configuration](../../../examples/flowdemo/builtin/config/default.yaml) defines a single `greeter` named `default`. Initialization follows dependency order. Closing uses the reverse order.

```yaml
components:
  greeter:
    default:
      backend: local
```

Use `refs` to select another configured instance by name. References may cross enabled plugins. An optional reference can be absent with `Ref(Greeter, optional=True)`. For a list use `Ref(Greeter, many=True)` and bind the instance names in order. A fallback `default_factory` can create the shared default when a required instance is absent. Choose only one of these options.

## Pass data between steps

![Separate request contexts, shared component](../../figure/steps.svg)

Add these classes to [greetings.py](../../../examples/flowdemo/core/steps/greetings.py). The first step stores a normalized value. The last step returns the answer.

```python
@register("normalize")
class Normalize(BaseStep):
    input_model = GreetRequest

    async def execute(self, ctx):
        ctx.values["person"] = ctx.request.name.strip().title()


@register("welcome")
class Welcome(BaseStep):
    greeter = Ref(Greeter)

    async def execute(self, ctx):
        ctx.metadata["language"] = ctx.request.language
        return self.greeter.greet(ctx.values["person"], ctx.request.language)
```

Merge `welcome` into the existing `jobs` in `examples/flowdemo/builtin/config/default.yaml`. Run `flowdemo run welcome name=ada --json` and check for `"Hello, Ada!"` in `answer` and `"en"` in `metadata.language`. After restarting the service, compare with `flowdemo welcome name=ada --json`.

```yaml
jobs:
  welcome:
    steps:
      - backend: normalize
      - backend: welcome
```

Use `ctx.request` for validated input, `ctx.values` for intermediate results and `ctx.metadata` for additional output. The framework wraps the final return value in `answer` and determines `success`. Avoid storing inputs on shared components.

## Configure dependencies

Components can use `Ref` too. Save this example as `examples/flowdemo/core/components/reporter.py`. Its `Settings` model validates the report title.

```python
from flowllm import BaseComponent, Ref, Settings, register

from .greeter import Greeter


class ReportSettings(Settings):
    title: str = "Summary"


@register("local")
class Reporter(BaseComponent):
    component_type = "reporter"
    settings_model = ReportSettings
    greeter = Ref(Greeter)
```

In `core/application.py`, import `reporter` alongside `greeter` and add it to `backends`. Merge the following `reporter` entry into the existing `components` mapping in `builtin/config/default.yaml`. Run `flowdemo config check` to verify the dependencies.

```yaml
components:
  reporter:
    default:
      backend: local
      settings:
        title: Daily
```

[Configuration](../reference/configuration.md)
