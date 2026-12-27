# 开发插件

[English](../../en/developers/plugins.md)

[新闻示例](../../../examples/news/)是一个可安装的插件，用请求中的来源名称统计新闻条数。

## 1. 声明入口

在 [pyproject.toml](../../../examples/news/pyproject.toml) 中，`news` 是在命令行选择插件时使用的名称，`flowllm_news` 是包含唯一一份 `plugin.yaml` 的包。

```toml
[project.entry-points."flowllm.plugins"]
news = "flowllm_news"

[tool.setuptools.package-data]
"flowllm_news" = ["plugin.yaml"]
```

FlowLLM 插件从 `flowllm` 导入公开类型。ReMe 插件使用自己的原生类和入口组。两套框架共享协议，独立打包框架代码。

## 2. 实现组件和 Step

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

[插件清单](../../../examples/news/flowllm_news/plugin.yaml)列出直接定义装饰类的模块。`steps` 对应 `flowllm_news.steps`。`defaults` 只存放此插件拥有的组件、任务和时间表。

插件时间表的 `job` 和 `on_start` 只能引用本插件的 Job。需要跨插件编排时，在应用 YAML 中声明时间表。执行记录和暂停状态使用时间表的完整名称，换用另一个同名插件时间表时不会继承原来的暂停状态。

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

## 3. 安装和试用

安装 FlowLLM 后，在仓库根目录查看发行包，检查配置，再调用一次任务。

```sh
python -m pip install ./examples/news
flowllm plugin list name=news
flowllm config check 'plugins=["news"]'
flowllm run 'plugins=["news"]' news_report 'sources=["A","B","A"]'
```

预期输出 `{"A": 2, "B": 1}`。安装后需显式启用。要在服务中运行，终端 A 执行 `flowllm start 'plugins=["news"]'`，终端 B 执行 `flowllm news_report 'sources=["A","B","A"]'`。

## 4. 依赖和覆盖

其他插件需要这些任务时可声明 `requires: [news]`。依赖会完整启用，包括已开启的时间表。重复依赖只加载一次。依赖缺失、循环依赖或选中重复入口会导致预检失败。两个已启用插件都定义了 `news_report` 时，即使只开放了一个，也要用完整名 `news.news_report` 调用。以下应用配置保留内部实现并关闭对外调用。

```yaml
plugins:
  - news
jobs:
  news.news_report:
    expose: false
```

[配置](../reference/configuration.md) · [组件](../concepts/steps.md)
