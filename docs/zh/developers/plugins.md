# 开发插件

[English](../../en/developers/plugins.md)

[News 插件](../../../examples/flowdemo/plugins/news/)随 [FlowDemo](../../../examples/) 一起安装。它只使用请求中的来源名称统计新闻条数。

## 1. 声明入口

在 [pyproject.toml](../../../examples/pyproject.toml) 中，`news` 是在命令行选择插件时使用的名称，`flowdemo.plugins.news` 是包含唯一一份 `plugin.yaml` 的包。

```toml
[project.entry-points."flowdemo.plugins"]
news = "flowdemo.plugins.news"

[project.entry-points."flowllm.plugins"]
news = "flowdemo.plugins.news"
```

插件从 `reme.app` 导入类型，直接依赖 `reme-ai[core]>=0.5.0,<0.6`。两个入口指向同一个插件。安装包包含 `plugin.yaml`，包入口按需导入应用，FlowLLM 加载 News 时无需导入问候代码。用 `FlowLLM.plugin_group()` 可以查看入口组名。框架会把应用名中的连字符换成下划线，例如 `finance-mcp` 从 `finance_mcp.plugins` 发现插件。

打包时加入插件清单、FlowDemo 默认配置和网页资源。

```toml
[tool.setuptools.package-data]
flowdemo = ["builtin/config/default.yaml", "static/index.html", "static/assets/*"]
"flowdemo.plugins.news" = ["plugin.yaml"]
```

## 2. 实现组件和 Step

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

[插件清单](../../../examples/flowdemo/plugins/news/plugin.yaml)列出直接定义装饰类的模块。`components.counter` 和 `steps.report` 都相对于 `flowdemo.plugins.news` 解析。`defaults` 只存放此插件拥有的组件、任务和时间表。

插件时间表的 `job` 和 `on_start` 只能引用本插件的 Job。需要跨插件编排时，在应用 YAML 中声明时间表。执行记录和暂停状态使用时间表的完整名称，换用另一个同名插件时间表时不会继承原来的暂停状态。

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

## 3. 安装和试用

在仓库根目录安装一次示例项目。已安装 FlowDemo 可跳过第一条命令。在终端 A 停止之前的 FlowDemo 服务，再启动启用了 News 的服务。

```sh
python -m pip install -e ./examples
flowdemo plugin list name=news
flowdemo config check 'plugins=["news"]'
flowdemo start 'plugins=["news"]'
```

在终端 B 调用两个任务，然后在启动目录停止服务。

```sh
flowdemo greet name=Flow
flowdemo news_report 'sources=["A","B","A"]'
flowdemo daemon stop
```

预期得到 `Hello, Flow!` 和 `{"A": 2, "B": 1}`。要在[参考应用](../../../flowllm/core/application.py)中复用这个插件，先用 `pip install -e .` 安装参考应用，再在终端 A 运行 `flowllm start 'plugins=["news"]'`。终端 B 运行 `flowllm news_report 'sources=["A","B","A"]'`，用 `flowllm daemon stop` 停服。

## 4. 依赖和覆盖

其他插件需要这些任务时可声明 `requires: [news]`。依赖会完整启用，包括已开启的时间表。重复依赖只加载一次。依赖缺失、循环依赖或选中重复入口会导致预检失败。两个已启用插件都定义了 `news_report` 时，即使只开放了一个，也要用完整名 `news.news_report` 调用。把下面的配置保存为 `private-news.yaml`，启动任一应用时传入 `config=private-news.yaml`。继承 `default` 能保留 FlowDemo 的问候功能或 FlowLLM 的 Machine 插件。两个应用都会加载 News，`news_report` 仅供内部调用，对 CLI、HTTP 和 MCP 隐藏。

```yaml
extends:
  - default
plugins:
  - news
jobs:
  news.news_report:
    expose: false
```

## 用 Machine 看插件如何工作

[参考应用](../../../flowllm/core/application.py)从 `reme.app` 导入 `Application`。[default.yaml](../../../flowllm/builtin/config/default.yaml) 在 `flowllm.plugins` 入口组中选择 `machine`。可以对照[入口声明](../../../pyproject.toml)和[插件清单](../../../flowllm/plugins/machine/plugin.yaml)看加载过程。

1. 加载器导入 `components.local` 和 `steps.status`。[Machine 组件](../../../flowllm/plugins/machine/components/local.py)使用 `@register("local")` 注册，清单为它配置一个默认实例。
2. [Step](../../../flowllm/plugins/machine/steps/status.py) 使用 `@register("machine_status_step")` 注册，`machine = Ref(Machine)` 注入已启动的实例。`input_model` 校验请求的指标列表。共享组件按需采样，每类结果缓存五秒。
3. `execute(self, ctx)` 的返回值进入 `answer`。分别查看 `answer.sections` 中每项的状态。例如，GPU 探测失败时仍可读取内存数据。

在仓库根目录执行 `pip install -e .`。启动 `flowllm start` 后，从另一终端运行 `flowllm help`，此时 Job 已启用，但对外不可见。执行 `flowllm daemon stop` 停服。若要在本地开放查询，在两个终端中设置相同的私密 `FLOWLLM_TOKEN`，再重启服务。

```sh
flowllm start jobs.machine.machine_status.expose=true
```

在另一个终端查看参数并调用。

```sh
flowllm help name=machine_status
flowllm machine_status 'sections=["memory","gpu"]' --json
flowllm daemon stop
```

有效令牌可以调用所有公开 Job。`flowllm start 'plugins=[]'` 会完全停用 Machine。CLI 指定的插件列表替换默认列表。要同时启用两个示例，执行 `flowllm start 'plugins=["machine","news"]'`。

[配置](../reference/configuration.md) · [组件](../concepts/steps.md)
