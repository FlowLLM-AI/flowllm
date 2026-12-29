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

插件从 `flowllm` 导入类型，直接依赖 `flowllm`。两个入口指向同一个插件。安装包包含 `plugin.yaml`，包入口按需导入应用，FlowLLM 加载 News 时无需导入问候代码。用 `FlowLLMApp.plugin_group()` 可以查看入口组名。框架会把应用名中的连字符换成下划线，例如 `finance-mcp` 从 `finance_mcp.plugins` 发现插件。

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

from flowllm import BaseComponent, register


@register("sources")
class SourceCounter(BaseComponent):
    component_type = "counter"

    def count(self, sources):
        return dict(Counter(sources))
```

在 `flowdemo/plugins/news/components/__init__.py` 中加入 `from .counter import SourceCounter` 和 `__all__ = ["SourceCounter"]`，Step 就能直接从组件包导入这个类。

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

先按[源码路线](../start/quickstart.md)获取仓库，在根目录安装两个包。若已有服务占用 8080 端口，先到对应启动目录停服，然后在终端 A 启动 FlowDemo。

```sh
pip install -e . -e ./examples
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

预期得到 `Hello, Flow!` 和 `{"A": 2, "B": 1}`。使用相同的环境[在 FlowLLM 中重复计数](../start/news.md)，再[验证插件发现和权限](testing.md)。

## 4. 依赖和覆盖

其他插件需要这些任务时可声明 `requires: [news]`。依赖会完整启用，包括已开启的时间表。重复依赖只加载一次。依赖缺失、循环依赖或选中重复入口会导致预检失败。两个已启用插件都定义了 `news_report` 时，即使只开放了一个，预检也会失败。请给 Job 起不同的名字，或者只启用其中一个插件。把下面的配置保存为 `private-news.yaml`，启动任一应用时传入 `config=private-news.yaml`。继承 `default` 能保留 FlowDemo 的问候功能或 FlowLLM 的 Machine 插件。两个应用都会加载 News，`news_report` 仅供内部调用，对 CLI、HTTP 和 MCP 隐藏。

```yaml
extends:
  - default
plugins:
  - news
jobs:
  news_report:
    expose: false
```

## 用 Machine 看插件如何工作

[FlowLLMApp](../../../flowllm/core/application.py) 通过 [default.yaml](../../../flowllm/builtin/config/default.yaml) 选择 `machine`。[入口声明](../../../pyproject.toml)中的 `machine = "flowllm.plugins"` 把插件名映射到包。FlowLLM 只内置一个插件，所以[清单](../../../flowllm/plugins/plugin.yaml)直接放在 `flowllm/plugins/`。如果一个包要提供多个能独立启用的插件，就给每个插件单独的入口、目录和清单。

| 位置 | 职责 |
| --- | --- |
| [plugin.yaml](../../../flowllm/plugins/plugin.yaml) | 列出定义 `@register` 类的模块，配置默认 Machine 实例和内部 Job `machine_status`。 |
| [schema/machine.py](../../../flowllm/plugins/schema/machine.py) | `MachineStatusRequest` 校验指标名，拒绝空列表和重复项。省略时选择全部指标。 |
| [steps/machine_status.py](../../../flowllm/plugins/steps/machine_status.py) | 通过 `input_model` 声明请求，用 `Ref(BaseMachine)` 取得组件，传入已校验的 `ctx.request`。 |
| [components/machine/base.py](../../../flowllm/plugins/components/machine/base.py) | `BaseMachine` 定义单项采样接口 `read`，合并并发请求，缓存五秒，并隔离单项失败。 |
| [components/machine/local.py](../../../flowllm/plugins/components/machine/local.py) | `LocalMachine(BaseMachine)` 用 `@register("local")` 注册。它读取本机计数器，按需加载 [GPU 探测](../../../flowllm/plugins/components/machine/gpu/)。 |

要换采样方式，继承 `BaseMachine` 并实现 `read(key)`。这个同步方法在线程中运行，返回 `(status, data, reason)`。不同分区可能同时采样。注册后端，把定义它的模块加入 `backends`，再把 `components.machine.default.backend` 设为注册名。参见[替换后端的测试](../../../tests/unit/test_machine.py)。

清单里的 `components.machine.local` 和 `steps.machine_status` 相对于 `flowllm.plugins` 解析。Python 包导出方便其他代码导入，注册时仍要指向类的定义模块。Step 返回的结果进入 `answer`。查看 `answer.sections` 可以分别判断每项是否成功。即使 GPU 探测失败，内存读数也能返回。

将 `flowllm config explain` 与 `flowllm config explain 'plugins=[]'` 的结果对照。前者在 `versions.plugins` 里有 `machine`，后者没有。两次的 `http` 列表里都没有 `machine_status`。检查[主机指标的可见性](../guide/machine.md)可以确认原因。

[配置](../reference/configuration.md) · [组件](../concepts/steps.md)
