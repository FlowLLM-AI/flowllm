# 开发插件

[English](../../en/developers/plugins.md)

[News 插件](../../../examples/flowdemo/plugins/news/)随 [FlowDemo](../../../examples/) 一起安装。它只使用请求中的来源名称统计新闻条数。

## 1. 声明入口

在 [pyproject.toml](../../../examples/pyproject.toml) 中，`news` 是在命令行选择插件时使用的名称，`flowdemo.plugins.news` 是包含唯一一份 `plugin.yaml` 的包。

```toml
[project.entry-points."flowdemo.plugins"]
greeting = "flowdemo.plugins.greeting"
news = "flowdemo.plugins.news"

[project.entry-points."flowllm.plugins"]
news = "flowdemo.plugins.news"
```

应用通过 `FlowLLMApp.plugin_group()` 找到插件。只有 FlowDemo 可以选用 Greeting，两个应用都可以选用 News。插件各有清单，都从 `flowllm` 导入公共类型。单独启用 News 时不会加载问候逻辑。

打包时包含两份插件清单、应用配置和静态资源。

```toml
[tool.setuptools.package-data]
flowdemo = ["py.typed", "builtin/config/default.yaml", "static/index.html", "static/assets/*"]
"flowdemo.plugins.greeting" = ["plugin.yaml"]
"flowdemo.plugins.news" = ["plugin.yaml"]
```

## 2. 定义组件、请求和 Step

在 [components/counter/](../../../examples/flowdemo/plugins/news/components/counter/) 的 `base.py` 里定义接口，在 `sources.py` 里注册具体实现。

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

在 [counter/__init__.py](../../../examples/flowdemo/plugins/news/components/counter/__init__.py) 中导出两种类型。请求放在 [schema/report.py](../../../examples/flowdemo/plugins/news/schema/report.py)。

```python
"""Inputs for the news report."""

from flowllm import Request


class NewsReportRequest(Request):
    sources: list[str]
```

[Step](../../../examples/flowdemo/plugins/news/steps/report.py) 读取已校验的字段，通过基类引用计数器。清单选择具体实现。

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

[插件清单](../../../examples/flowdemo/plugins/news/plugin.yaml)相对于 `flowdemo.plugins.news` 解析 `components.counter.sources` 和 `steps.report`。列出直接定义注册类的模块。`defaults` 只存放本插件的组件、任务和时间表。

插件时间表的 `job` 和 `on_start` 只能引用本插件的 Job。需要跨插件编排时，在应用 YAML 中声明时间表。执行记录和暂停状态使用时间表的完整名称，换用另一个同名插件时间表时不会继承原来的暂停状态。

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

## 3. 安装和试用

先按[源码路线](../start/quickstart.md)获取仓库，在根目录安装两个包。若已有服务占用 8080 端口，先到对应启动目录停服，然后在终端 A 启动 FlowDemo。

```sh
pip install -e . -e ./examples
flowdemo plugin list name=news
flowdemo config check 'plugins=["greeting","news"]'
flowdemo start 'plugins=["greeting","news"]'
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

[FlowLLMApp](../../../flowllm/core/application.py) 通过 [default.yaml](../../../flowllm/builtin/config/default.yaml) 选择 `machine`。[入口声明](../../../pyproject.toml)将 `machine` 映射到 `flowllm.plugins.machine`。[清单](../../../flowllm/plugins/machine/plugin.yaml)、组件、请求模型和 Step 都放在 `plugins/machine/` 下。

| 位置 | 职责 |
| --- | --- |
| [plugin.yaml](../../../flowllm/plugins/machine/plugin.yaml) | 列出定义 `@register` 类的模块，配置默认 Machine 实例和内部 Job `machine_status`。 |
| [schema/machine.py](../../../flowllm/plugins/machine/schema/machine.py) | `MachineStatusRequest` 校验指标名，拒绝空列表和重复项。省略时选择全部指标。 |
| [steps/machine_status.py](../../../flowllm/plugins/machine/steps/machine_status.py) | 通过 `input_model` 声明请求，用 `Ref(BaseMachine)` 取得组件，传入已校验的 `ctx.request`。 |
| [components/machine/base.py](../../../flowllm/plugins/machine/components/machine/base.py) | `BaseMachine` 定义单项采样接口 `read`，合并并发请求，缓存五秒，并隔离单项失败。 |
| [components/machine/local.py](../../../flowllm/plugins/machine/components/machine/local.py) | `LocalMachine(BaseMachine)` 用 `@register("local")` 注册。它读取本机计数器，按需加载 [GPU 探测](../../../flowllm/plugins/machine/components/machine/gpu/)。 |

要换采样方式，继承 `BaseMachine` 并实现 `read(key)`。这个同步方法在线程中运行，返回 `(status, data, reason)`。不同分区可能同时采样。注册后端，把定义它的模块加入 `backends`，再把 `components.machine.default.backend` 设为注册名。参见[替换后端的测试](../../../tests/unit/test_machine.py)。

清单里的 `components.machine.local` 和 `steps.machine_status` 相对于 `flowllm.plugins.machine` 解析。Python 包导出方便其他代码导入，注册时仍要指向类的定义模块。Step 返回的结果进入 `answer`。查看 `answer.sections` 可以分别判断每项是否成功。即使 GPU 探测失败，内存读数也能返回。

将 `flowllm config explain` 与 `flowllm config explain 'plugins=[]'` 的结果对照。前者在 `versions.plugins` 里有 `machine`，后者没有。两次的 `http` 列表里都没有 `machine_status`。检查[主机指标的可见性](../guide/machine.md)可以确认原因。

[配置](../reference/configuration.md) · [组件](../concepts/steps.md)
