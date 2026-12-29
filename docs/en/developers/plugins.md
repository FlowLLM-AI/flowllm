# Develop a plugin

[中文](../../zh/developers/plugins.md)

The [News plugin](../../../examples/flowdemo/plugins/news/) ships with [FlowDemo](../../../examples/). It counts items by source using only the data supplied in the request.

## 1. Declare an entry point

In [pyproject.toml](../../../examples/pyproject.toml), `news` is the command-line selection name. `flowdemo.plugins.news` is the package containing the single `plugin.yaml` manifest.

```toml
[project.entry-points."flowdemo.plugins"]
greeting = "flowdemo.plugins.greeting"
news = "flowdemo.plugins.news"

[project.entry-points."flowllm.plugins"]
news = "flowdemo.plugins.news"
```

The host discovers plugins through `FlowLLMApp.plugin_group()`. FlowDemo owns Greeting. Both hosts can select News. Each plugin package has its own manifest and imports public types from `flowllm`. Loading News leaves the greeting code unloaded.

Include both manifests, the application configuration and the web assets in the wheel.

```toml
[tool.setuptools.package-data]
flowdemo = ["py.typed", "builtin/config/default.yaml", "static/index.html", "static/assets/*"]
"flowdemo.plugins.greeting" = ["plugin.yaml"]
"flowdemo.plugins.news" = ["plugin.yaml"]
```

## 2. Define a component, request and step

Start in [components/counter/](../../../examples/flowdemo/plugins/news/components/counter/). Declare the contract in `base.py` and register a concrete implementation in `sources.py`.

```python
"""Contract for news counters."""

from abc import ABC, abstractmethod

from flowllm import BaseComponent


class BaseCounter(BaseComponent, ABC):
    component_type = "counter"

    @abstractmethod
    def count(self, sources: list[str]) -> dict[str, int]:
        """Return the number of articles per source."""
```

```python
"""Count articles by source."""

from collections import Counter

from flowllm import register

from .base import BaseCounter


@register("sources")
class SourceCounter(BaseCounter):
    def count(self, sources: list[str]) -> dict[str, int]:
        return dict(Counter(sources))
```

Export both types from [counter/__init__.py](../../../examples/flowdemo/plugins/news/components/counter/__init__.py). Keep the request in [schema/report.py](../../../examples/flowdemo/plugins/news/schema/report.py).

```python
"""Inputs for the news report."""

from flowllm import Request


class NewsReportRequest(Request):
    sources: list[str]
```

The [Step](../../../examples/flowdemo/plugins/news/steps/report.py) receives validated fields and references the counter by its base class. The manifest chooses the implementation.

```python
"""Summarize the sources of a batch of news items."""

from flowllm import BaseStep, JobContext, Ref, register

from ..components.counter import BaseCounter
from ..schema import NewsReportRequest


@register("news_report_step")
class NewsReportStep(BaseStep):
    input_model = NewsReportRequest
    counter = Ref(BaseCounter)

    async def execute(self, ctx: JobContext[NewsReportRequest]) -> dict[str, int]:
        return self.counter.count(ctx.request.sources)
```

The [manifest](../../../examples/flowdemo/plugins/news/plugin.yaml) resolves `components.counter.sources` and `steps.report` relative to `flowdemo.plugins.news`. List the modules that define the registered classes. Use `defaults` for this plugin’s components, jobs and schedules.

A plugin schedule can target its own jobs in `job` and `on_start`. Define cross-plugin schedules in application YAML. A schedule keeps its full name in execution records and pause state, so a different plugin that later uses the same short name starts independently.

```yaml
backends:
  - components.counter.sources
  - steps.report

defaults:
  components:
    counter:
      default:
        backend: sources

  jobs:
    news_report:
      description: Count items by news source.
      description_zh: 按新闻来源统计条数。
      steps:
        - backend: news_report_step
```

## 3. Install and try it

Use the [source checkout](../start/quickstart.md). In the repository root, install both packages if needed. Stop any service using port 8080 in its launch directory, then start FlowDemo in terminal A.

```sh
pip install -e . -e ./examples
flowdemo plugin list name=news
flowdemo config check 'plugins=["greeting","news"]'
flowdemo start 'plugins=["greeting","news"]'
```

In terminal B call both jobs, then stop the service in the launch directory.

```sh
flowdemo greet name=Flow
flowdemo news_report 'sources=["A","B","A"]'
flowdemo daemon stop
```

Expect `Hello, Flow!` and `{"A": 2, "B": 1}`. [Repeat the count in FlowLLM](../start/news.md) using the same installation. Then [verify discovery and permissions](testing.md).

## 4. Dependencies and overrides

Another plugin using these jobs can declare `requires: [news]`. Dependencies activate fully, including enabled schedules. A shared dependency loads once. Missing dependencies, cycles and duplicate entry points fail preflight. If two enabled plugins define `news_report`, preflight fails even when only one is public. Give the jobs distinct names or enable just one plugin. Save the following as `private-news.yaml` and start either app with `config=private-news.yaml`. Extending `default` keeps FlowDemo’s greetings or FlowLLM’s Machine plugin. Both apps load News for internal calls and hide `news_report` from CLI, HTTP and MCP.

```yaml
extends:
  - default
plugins:
  - news
jobs:
  news_report:
    expose: false
```

## How the Machine plugin works

[FlowLLMApp](../../../flowllm/core/application.py) selects `machine` in [default.yaml](../../../flowllm/builtin/config/default.yaml). The [entry point](../../../pyproject.toml) maps `machine` to `flowllm.plugins.machine`. The [manifest](../../../flowllm/plugins/machine/plugin.yaml), components, schema and steps live together under `plugins/machine/`.

| Location | Responsibility |
| --- | --- |
| [plugin.yaml](../../../flowllm/plugins/machine/plugin.yaml) | Lists the modules that define the registered classes and configures the default Machine instance and internal `machine_status` job. |
| [schema/machine.py](../../../flowllm/plugins/machine/schema/machine.py) | `MachineStatusRequest` checks section names and rejects empty lists and duplicates. Omitting the list selects all sections. |
| [steps/machine_status.py](../../../flowllm/plugins/machine/steps/machine_status.py) | Declares the request with `input_model`, gets the component through `Ref(BaseMachine)` and passes the validated `ctx.request` to it. |
| [components/machine/base.py](../../../flowllm/plugins/machine/components/machine/base.py) | `BaseMachine` defines the single-section `read` contract, shares concurrent probes, caches results for five seconds and isolates failures. |
| [components/machine/local.py](../../../flowllm/plugins/machine/components/machine/local.py) | `LocalMachine(BaseMachine)` registers as `@register("local")`. It reads local counters and loads [GPU probes](../../../flowllm/plugins/machine/components/machine/gpu/) on demand. |

To change how a section is read, subclass `BaseMachine` and implement `read(key)`. This synchronous method runs in a worker thread and returns `(status, data, reason)`. Different sections may run concurrently. Register the backend, add its module to `backends` and set `components.machine.default.backend` to its registered name. The [backend substitution test](../../../tests/unit/test_machine.py) uses the same step with a simulated machine.

The manifest resolves `components.machine.local` and `steps.machine_status` relative to `flowllm.plugins.machine`. Package exports simplify Python imports. Registration still needs the module that defines the class. The step returns metrics in `answer`. Inspect each entry in `answer.sections` separately. A failed GPU probe can still leave valid memory readings.

Compare `flowllm config explain` and `flowllm config explain 'plugins=[]'`. Only the first includes `machine` in `versions.plugins`. Both omit `machine_status` from `http`. See [how to check host metrics visibility](../guide/machine.md) to find out why.

[Configuration](../reference/configuration.md) · [Components](../concepts/steps.md)
