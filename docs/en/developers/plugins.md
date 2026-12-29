# Develop a plugin

[中文](../../zh/developers/plugins.md)

The [News plugin](../../../examples/flowdemo/plugins/news/) ships with [FlowDemo](../../../examples/). It counts items by source using only the data supplied in the request.

## 1. Declare an entry point

In [pyproject.toml](../../../examples/pyproject.toml), `news` is the command-line selection name. `flowdemo.plugins.news` is the package containing the single `plugin.yaml` manifest.

```toml
[project.entry-points."flowdemo.plugins"]
news = "flowdemo.plugins.news"

[project.entry-points."flowllm.plugins"]
news = "flowdemo.plugins.news"
```

The plugin imports its types from `flowllm` and depends directly on `flowllm`. Both entries point to one plugin. The package includes `plugin.yaml` in the wheel, and its lazy application import lets FlowLLM load News without importing the greeting code. Use `FlowLLMApp.plugin_group()` to check the entry point group. The framework replaces hyphens with underscores, so `finance-mcp` discovers plugins under `finance_mcp.plugins`.

Include the plugin manifest alongside FlowDemo’s default configuration and web assets.

```toml
[tool.setuptools.package-data]
flowdemo = ["builtin/config/default.yaml", "static/index.html", "static/assets/*"]
"flowdemo.plugins.news" = ["plugin.yaml"]
```

## 2. Implement a component and a step

`flowdemo/plugins/news/components/counter.py`

```python
"""Count articles per source."""

from collections import Counter

from flowllm import BaseComponent, register


@register("sources")
class SourceCounter(BaseComponent):
    component_type = "counter"

    def count(self, sources):
        return dict(Counter(sources))
```

Re-export `SourceCounter` with `from .counter import SourceCounter` and `__all__ = ["SourceCounter"]` in `flowdemo/plugins/news/components/__init__.py`. The Step can import it from the component package.

`flowdemo/plugins/news/steps/report.py`

```python
from flowllm import BaseStep, Ref, Request, register

from ..components import SourceCounter


class Report(Request):
    sources: list[str]


@register("count_news")
class CountNews(BaseStep):
    input_model = Report
    counter = Ref(SourceCounter)

    async def execute(self, ctx):
        return self.counter.count(ctx.request.sources)
```

The [manifest](../../../examples/flowdemo/plugins/news/plugin.yaml) lists the modules defining decorated classes. `components.counter` and `steps.report` resolve relative to `flowdemo.plugins.news`. Put only plugin-owned components, jobs and schedules under `defaults`.

A plugin schedule can target its own jobs in `job` and `on_start`. Define cross-plugin schedules in application YAML. A schedule keeps its full name in execution records and pause state, so a different plugin that later uses the same short name starts independently.

```yaml
backends:
  - components.counter
  - steps.report
defaults:
  components:
    counter:
      default:
        backend: sources
  jobs:
    news_report:
      description: Count items by news source.
      steps:
        - backend: count_news
```

## 3. Install and try it

Use the [source checkout](../start/quickstart.md). In the repository root, install both packages if needed. Stop any service using port 8080 in its launch directory, then start FlowDemo in terminal A.

```sh
pip install -e . -e ./examples
flowdemo plugin list name=news
flowdemo config check 'plugins=["news"]'
flowdemo start 'plugins=["news"]'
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

[FlowLLMApp](../../../flowllm/core/application.py) selects `machine` through [default.yaml](../../../flowllm/builtin/config/default.yaml). The [entry point](../../../pyproject.toml) maps the plugin name to its package with `machine = "flowllm.plugins"`. FlowLLM ships one plugin, so its [manifest](../../../flowllm/plugins/plugin.yaml) lives directly in `flowllm/plugins/`. For independently selectable plugins in one distribution, give each its own entry point, directory and manifest.

| Location | Responsibility |
| --- | --- |
| [plugin.yaml](../../../flowllm/plugins/plugin.yaml) | Lists the modules that define the registered classes and configures the default Machine instance and internal `machine_status` job. |
| [schema/machine.py](../../../flowllm/plugins/schema/machine.py) | `MachineStatusRequest` checks section names and rejects empty lists and duplicates. Omitting the list selects all sections. |
| [steps/machine_status.py](../../../flowllm/plugins/steps/machine_status.py) | Declares the request with `input_model`, gets the component through `Ref(BaseMachine)` and passes the validated `ctx.request` to it. |
| [components/machine/base.py](../../../flowllm/plugins/components/machine/base.py) | `BaseMachine` defines the single-section `read` contract, shares concurrent probes, caches results for five seconds and isolates failures. |
| [components/machine/local.py](../../../flowllm/plugins/components/machine/local.py) | `LocalMachine(BaseMachine)` registers as `@register("local")`. It reads local counters and loads [GPU probes](../../../flowllm/plugins/components/machine/gpu/) on demand. |

To change how a section is read, subclass `BaseMachine` and implement `read(key)`. This synchronous method runs in a worker thread and returns `(status, data, reason)`. Different sections may run concurrently. Register the backend, add its module to `backends` and set `components.machine.default.backend` to its registered name. The [backend substitution test](../../../tests/unit/test_machine.py) uses the same step with a simulated machine.

The manifest resolves `components.machine.local` and `steps.machine_status` relative to `flowllm.plugins`. Package exports simplify Python imports. Registration still needs the module that defines the class. The step returns metrics in `answer`. Inspect each entry in `answer.sections` separately. A failed GPU probe can still leave valid memory readings.

Compare `flowllm config explain` and `flowllm config explain 'plugins=[]'`. Only the first includes `machine` in `versions.plugins`. Both omit `machine_status` from `http`. See [how to check host metrics visibility](../guide/machine.md) to find out why.

[Configuration](../reference/configuration.md) · [Components](../concepts/steps.md)
