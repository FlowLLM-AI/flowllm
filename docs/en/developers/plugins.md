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

The plugin imports its types from `reme.app` and depends directly on `reme-ai[core]>=0.5.0,<0.6`. Both entries point to one plugin. The package includes `plugin.yaml` in the wheel, and its lazy application import lets FlowLLM load News without importing the greeting code. Use `FlowLLM.plugin_group()` to check the entry point group. The framework replaces hyphens with underscores, so `finance-mcp` discovers plugins under `finance_mcp.plugins`.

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

from reme.app import BaseComponent, register


@register("sources")
class SourceCounter(BaseComponent):
    component_type = "counter"

    def count(self, sources):
        return dict(Counter(sources))
```

`flowdemo/plugins/news/steps/report.py`

```python
from reme.app import BaseStep, Ref, Request, register

from ..components.counter import SourceCounter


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

From the repository root, install the example project once. If you already installed FlowDemo, skip the first command. In terminal A, stop any previous FlowDemo service and start a new one with News enabled.

```sh
python -m pip install -e ./examples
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

Expect `Hello, Flow!` and `{"A": 2, "B": 1}`. To try the same plugin with the [reference app](../../../flowllm/core/application.py), install the reference app with `pip install -e .` and run `flowllm start 'plugins=["news"]'` in terminal A. Call `flowllm news_report 'sources=["A","B","A"]'` in terminal B and stop it with `flowllm daemon stop`.

## 4. Dependencies and overrides

Another plugin using these jobs can declare `requires: [news]`. Dependencies activate fully, including enabled schedules. A shared dependency loads once. Missing dependencies, cycles and duplicate entry points fail preflight. If two enabled plugins define `news_report`, use `news.news_report` even when just one is public. Save the following as `private-news.yaml` and start either app with `config=private-news.yaml`. Extending `default` keeps FlowDemo’s greetings or FlowLLM’s Machine plugin. Both apps load News for internal calls and hide `news_report` from CLI, HTTP and MCP.

```yaml
extends:
  - default
plugins:
  - news
jobs:
  news.news_report:
    expose: false
```

## How the Machine plugin works

The [reference app](../../../flowllm/core/application.py) imports `Application` from `reme.app`. Its [default.yaml](../../../flowllm/builtin/config/default.yaml) selects `machine` in the `flowllm.plugins` group. Inspect the [entry point](../../../pyproject.toml) and [manifest](../../../flowllm/plugins/machine/plugin.yaml).

1. The loader imports `components.local` and `steps.status`. The [Machine component](../../../flowllm/plugins/machine/components/local.py) uses `@register("local")`. The manifest configures one default instance.
2. The [step](../../../flowllm/plugins/machine/steps/status.py) uses `@register("machine_status_step")` and `machine = Ref(Machine)`. Its `input_model` validates the requested sections. The shared component samples only those sections, caching each for five seconds.
3. `execute(self, ctx)` returns the metrics as `answer`. Check each entry in `answer.sections`. For example, if a GPU probe fails, the response can still include memory data.

Install with `pip install -e .`. Run `flowllm start` and inspect `flowllm help` from another terminal. The job is enabled but hidden. Stop the service with `flowllm daemon stop`. To publish it locally, set the same private `FLOWLLM_TOKEN` in both terminals, then start the service again.

```sh
flowllm start jobs.machine.machine_status.expose=true
```

In the other terminal, inspect the input and make a request.

```sh
flowllm help name=machine_status
flowllm machine_status 'sections=["memory","gpu"]' --json
flowllm daemon stop
```

A valid token grants access to every exposed job. `flowllm start 'plugins=[]'` disables Machine entirely. A CLI plugin list replaces the configured list. To enable both examples use `flowllm start 'plugins=["machine","news"]'`.

[Configuration](../reference/configuration.md) · [Components](../concepts/steps.md)
