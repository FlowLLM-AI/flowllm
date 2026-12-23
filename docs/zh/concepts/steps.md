# Step 与组件

[English](../../en/concepts/steps.md)

每次请求都会创建自己的 Step 和上下文。组件可以跨请求复用，让多个 Job 共用同一份资源，同时各自保存本次调用的输入。

## 1. 在不同 Job 中共用组件

[FlowDemo](../developers/first-app.md) 的 `GreetStep` 和 `LanguagesStep` 都声明了 `greeter = Ref(Greeter)`。[组件定义](../../../flowdemo/flowdemo/greetings.py)将 `Greeter` 注册为 `greeter` 类型的 `local` 实现。

```yaml
components:
  greeter:
    default: {backend: local}
```

两个 Job 在 [default.yaml](../../../flowdemo/flowdemo/default.yaml) 中都选择 `refs: {greeter: default}`。每个应用实例只启动一次该组件。每次调用 Job 都会创建独立的上下文，同一次调用中的所有 Step 共享这个上下文。

## 2. 在多个 Step 之间传递数据

`welcome` 先整理姓名，再交给共用的 `Greeter` 生成问候语。

![Normalize 分别把 ada 和 lin 转成 Ada 和 Lin。每次调用的 Welcome 都从自己的上下文读取名字，交给共享的 Greeter 生成问候语。](../../figure/steps.svg)

在 [greetings.py](../../../flowdemo/flowdemo/greetings.py) 中增加下面两个 Step，并把 `Normalize` 和 `Welcome` 加入 `__all__`。

```python
@register("normalize")
class Normalize(BaseStep):
    async def execute(self, ctx):
        ctx.values["person"] = ctx.arguments["name"].strip().title()

@register("welcome")
class Welcome(BaseStep):
    greeter = Ref(Greeter)

    async def execute(self, ctx):
        ctx.response.answer = self.greeter.greet(ctx.values["person"])
```

同一个实现可以声明多个名字，例如 `@register("welcome", "greet_user")`。同一类别内的名字必须唯一。若有一个名字冲突，本次声明的所有名字都不会生效。

多 Step Job 在配置中统一描述输入。把 `welcome` 合并到已有 `jobs` 下，保留 `greeter` 组件。

```yaml
jobs:
  welcome:
    exposure: tool
    effect: read
    parameters:
      properties:
        name: {type: string, minLength: 1}
      required: [name]
    steps:
      - {backend: normalize}
      - {backend: welcome, refs: {greeter: default}}
```

在应用默认配置 `access.roles.public.jobs` 下加入 `welcome: {}`，重新启动服务，执行 `flowdemo welcome name=ada`，预期返回 `Hello, Ada!`。

同一次调用的 Step 共用一个 `ctx.request`。用 YAML `parameters` 时它是字典，读取 `ctx.request["name"]`。任一 Step 声明了 `input_model` 时，省略 `parameters`，用 `ctx.request.name` 读取属性。其他 Step 可省略模型或声明同一个类。模型冲突会在装配时报告。

| 上下文字段 | 用法 |
| --- | --- |
| `request` / `arguments` | 校验后的模型或字典，以及只读的顶层参数映射 |
| `values` | 仅本次调用共享的中间值 |
| `response.answer` | 返回给调用方的业务结果 |
| `caller` / `execution` | 调用者与本次执行信息 |
| `logger` / `cancelled` | 应用日志与取消信号 |
| `await ctx.emit(value)` | 给流式 Job 发送一条数据 |

从 `flowllm` 导入 `FlowError`，抛出 `FlowError("invalid_request", "name")` 可报告可预期的错误。也可调用 `ctx.response.fail(error)`，当前 Step 结束后框架会跳过后续步骤。

如果调用时才知道组件实例名，可以先用 `ctx.app.graph.names("greeter")` 列出配置和宿主提供的实例，再用 `await ctx.app.graph.get("greeter", name)` 按需启动并获取实例。列出名称不会启动组件。实例名来自请求时，先检查调用方是否有权访问该实例。

## 3. 组件之间的依赖

组件和 Step 都用 `Ref` 声明依赖。启动前检查名称、类型和依赖环，按需加载的组件也会检查。

```python
from flowllm import Settings


class ReportSettings(Settings):
    title: str = "Summary"


@register("local")
class Reporter(BaseComponent):
    component_type = "reporter"
    settings_model = ReportSettings
    greeter = Ref(Greeter)
```

```yaml
components:
  greeter:
    default: {backend: local}
  reporter:
    default:
      backend: local
      refs: {greeter: default}
      settings: {title: Daily}
```

通过 `self.settings.title` 读取标题。应用配置用 `ctx.settings`，本次输入用 `ctx.request`，中间值用 `ctx.values`。JSON 的最后一个 Step 可声明 `output_model`，流式 Job 可由一个 Step 声明 `event_model`。
