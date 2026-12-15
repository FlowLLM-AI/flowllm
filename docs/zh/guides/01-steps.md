# Step 与组件

[English](../../en/guides/01-steps.md)

简单的问候只需要[一个 Step](../getting-started/02-first-tool.md)。当多个工具要复用同一个客户端或一段业务逻辑时，可以把它提取成组件。

## 1. 把问候逻辑交给组件

以下是 [FlowApp](../../flowapp/flowapp/__init__.py) 的扩展示例。保留原有的应用入口，用下面的代码替换 `DemoStep` 和 `register`。这里同时示范用 Python 的 `input_model` 声明参数，给 `name` 设置默认值。

```python
from flowllm import BaseComponent, BaseStep, Ref, Request
from pydantic import Field


class Greeter(BaseComponent):
    component_type = "greeter"

    def greet(self, name: str) -> str:
        return f"Hello, {name}!"


class DemoRequest(Request):
    name: str = Field(default="flowllm", min_length=1)


class DemoStep(BaseStep):
    input_model = DemoRequest
    greeter = Ref(Greeter)

    async def execute(self):
        ctx = self.context
        ctx.response.answer = self.greeter.greet(ctx.request.name)


def register(registry):
    registry.register("greeter", "local", Greeter)
    registry.register("step", "demo_step", DemoStep)
```

把[配置文件](../../flowapp/flowapp/default.yaml)中的 `jobs` 整段替换为以下内容，移除原来的 `parameters`。`greeter` 是组件类型，`local` 是实现名称，`default` 是实例名。

```yaml
components:
  greeter:
    default: {backend: local}
jobs:
  demo:
    description: Greet a person by name.
    enable_serve: true
    steps:
      - {backend: demo_step, greeter: default}
```

`Ref(Greeter)` 把配置中的 `greeter: default` 解析为组件对象。每次执行都会创建新的 `DemoStep`，它们拿到同一个已启动的组件。

## 2. 在多个 Step 之间传递数据

新增一个 `welcome` Job，先整理姓名，再生成问候语。问候 Ada 和 Lin 的两次调用共用一个 `Greeter`，各自保存自己的 `person` 值。

![Normalize 分别把 ada 和 lin 转成 Ada 和 Lin。每次调用的 Welcome 都从自己的上下文读取名字，交给共享的 Greeter 生成问候语。](../../figure/steps.svg)

将下面两个 Step 与 `Greeter` 放在同一模块。

```python
class Normalize(BaseStep):
    async def execute(self):
        ctx = self.context
        ctx.values["person"] = ctx.arguments["name"].strip().title()


class Welcome(BaseStep):
    greeter = Ref(Greeter)

    async def execute(self):
        ctx = self.context
        ctx.response.answer = self.greeter.greet(ctx.values["person"])
```

在上面的 `register(registry)` 函数末尾追加两行。

```python
registry.register("step", "normalize", Normalize)
registry.register("step", "welcome", Welcome)
```

多 Step Job 在配置中统一描述输入。把下面的 `welcome` 合并到已有 `jobs` 下，保留 `greeter` 组件。

```yaml
jobs:
  welcome:
    parameters:
      properties:
        name: {type: string, minLength: 1}
      required: [name]
    steps:
      - {backend: normalize}
      - {backend: welcome, greeter: default}
```

运行 `flowapp start job=welcome name=ada` 应得到 `Hello, Ada!`。单 Step 已声明 `input_model` 时，不能再给同一个 Job 设置 `parameters`。

| 上下文字段 | 用法 |
| --- | --- |
| `request` / `arguments` | 校验后的模型或字典，以及只读的顶层参数映射 |
| `values` | 仅本次调用共享的中间值 |
| `response.answer` | 返回给调用方的业务结果 |
| `caller` / `execution` | 调用者与本次执行信息 |
| `logger` / `cancelled` | 应用日志与取消信号 |
| `await ctx.emit(value)` | 给流式 Job 发送一条数据 |

从 `flowllm` 导入 `FlowError`，抛出 `FlowError("invalid_request", "name")` 可报告可预期的错误。也可调用 `ctx.response.fail(error)`，当前 Step 结束后框架会跳过后续步骤。

## 3. 组件之间的依赖

组件在构造函数中用 `bind()` 声明依赖，等启动时再使用。例如下面的组件可以从 `settings` 接收其他非依赖配置。

```python
class Reporter(BaseComponent):
    component_type = "reporter"

    def __init__(self, *, greeter, **settings):
        super().__init__(**settings)
        self.greeter = self.bind(greeter, Greeter)
```

注册 `Reporter` 后，实例配置中的 `greeter: default` 指向前面的问候组件。连接放在 `_start()` 打开，在 `_close()` 释放，后者也要能处理启动中途失败的情况。只有声明为 `optional=True` 的依赖才可以省略实例名。

[Job 与调度](02-jobs.md) · [组件依赖解析](../../../flowllm/core/graph.py) · [文档首页](../index.md)
