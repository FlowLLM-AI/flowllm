# Develop a plugin

[中文](../../zh/developers/plugins.md)

The [news example](../../../examples/news/) is an installable package that counts items by source. It uses only data supplied in the request.

## 1. Declare an entry point

In [pyproject.toml](../../../examples/news/pyproject.toml), `news` is the command-line selection name. `flowllm_news` is the package containing the single `plugin.yaml` manifest.

```toml
[project.entry-points."flowllm.plugins"]
news = "flowllm_news"

[tool.setuptools.package-data]
"flowllm_news" = ["plugin.yaml"]
```

A FlowLLM plugin imports the public types from `flowllm`. ReMe plugins use their own native classes and entry group. The two frameworks share the protocol and package their framework code independently.

## 2. Implement a component and a step

```python
from collections import Counter

from flowllm import BaseComponent, BaseStep, Ref, Request, register


class Report(Request):
    sources: list[str]


@register("sources")
class SourceCounter(BaseComponent):
    component_type = "counter"

    def count(self, sources):
        return dict(Counter(sources))


@register("count_news")
class CountNews(BaseStep):
    input_model = Report
    counter = Ref(SourceCounter)

    async def execute(self, ctx):
        return self.counter.count(ctx.request.sources)
```

The [manifest](../../../examples/news/flowllm_news/plugin.yaml) lists the modules defining decorated classes. `steps` resolves to `flowllm_news.steps`. Put only plugin-owned components, jobs and schedules under `defaults`.

A plugin schedule can target its own jobs in `job` and `on_start`. Define cross-plugin schedules in application YAML. A schedule keeps its full name in execution records and pause state, so a different plugin that later uses the same short name starts independently.

```yaml
backends:
  - steps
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

From the FlowLLM checkout with FlowLLM installed, inspect the distribution, validate its wiring, then call the job once.

```sh
python -m pip install ./examples/news
flowllm plugin list name=news
flowllm config check 'plugins=["news"]'
flowllm run 'plugins=["news"]' news_report 'sources=["A","B","A"]'
```

Expect `{"A": 2, "B": 1}`. Installing the package leaves it inactive. For a running service use `flowllm start 'plugins=["news"]'` in terminal A. In terminal B call `flowllm news_report 'sources=["A","B","A"]'`.

## 4. Dependencies and overrides

Another plugin using these jobs can declare `requires: [news]`. Dependencies activate fully, including enabled schedules. A shared dependency loads once. Missing dependencies, cycles and duplicate entry points fail preflight. If two enabled plugins define `news_report`, use `news.news_report` even when just one is public. To keep its implementation available internally while hiding it from the service, use an application file like this.

```yaml
plugins:
  - news
jobs:
  news.news_report:
    expose: false
```

[Configuration](../reference/configuration.md) · [Components](../concepts/steps.md)
