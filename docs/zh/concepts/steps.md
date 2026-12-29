# Step 和组件

[English](../../en/concepts/steps.md)

[FlowDemo](../developers/first-app.md) 里的 `greet` 和 `languages` 共用一个 [Greeter](../../../examples/flowdemo/core/components/greeter.py)。它保存两份问候模板。调用 `greet` 时，姓名只属于这一次请求。下次调用会创建新的 Step 和上下文。

[News](../start/news.md) 用同样的方法复用 [SourceCounter](../../../examples/flowdemo/plugins/news/components/counter.py)。每次计数都新建一个计数表。先传 `["A","A"]`，再传 `["A"]`，第二次得到 `{"A": 1}`。

## 共享组件

两个 Step 都声明 `greeter = Ref(Greeter)`。[默认配置](../../../examples/flowdemo/builtin/config/default.yaml)提供名为 `default` 的 `greeter` 实例。组件按依赖顺序初始化，反向关闭。

```yaml
components:
  greeter:
    default:
      backend: local
```

用 `refs` 选择其他具名实例。引用可以跨已启用的插件。`Ref(Greeter, optional=True)` 允许实例缺失。`Ref(Greeter, many=True)` 按配置顺序注入实例列表。也可以使用 `default_factory` 在缺少默认实例时创建共享实例。这三个选项只能选一个。

## 在 Step 之间传值

![独立的请求上下文和共享组件](../../figure/steps.svg)

将下面的类添加到 [greetings.py](../../../examples/flowdemo/core/steps/greetings.py)。第一个 Step 存储规范化结果，最后一个 Step 返回答案。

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

将 `welcome` 合并到 `examples/flowdemo/builtin/config/default.yaml` 已有的 `jobs` 下。先运行 `flowdemo run welcome name=ada --json`，应看到 `answer` 为 `"Hello, Ada!"`，`metadata.language` 为 `"en"`。重启服务后可用 `flowdemo welcome name=ada --json` 对照同一结果。

```yaml
jobs:
  welcome:
    steps:
      - backend: normalize
      - backend: welcome
```

`ctx.request` 接收校验后的输入，`ctx.values` 存中间结果，`ctx.metadata` 存补充输出。框架把最后一步的返回值放进 `answer` 并确定 `success`。请求数据不要存入共享组件。

## 配置依赖

组件也可以使用 `Ref`。把下面的示例保存为 `examples/flowdemo/core/components/reporter.py`。它用 `Settings` 定义并校验报告标题。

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

在 `core/application.py` 中同时导入 `greeter` 和 `reporter`，把 `reporter` 加入 `backends`。将下面的 `reporter` 条目并入 `builtin/config/default.yaml` 原有的 `components` 映射。运行 `flowdemo config check` 验证依赖关系。

```yaml
components:
  reporter:
    default:
      backend: local
      settings:
        title: Daily
```

[配置](../reference/configuration.md)
