# Step 与组件

[English](../../en/guides/01-steps.md)

## 1. 在不同 Job 中共用组件

[FlowDemo](../getting-started/02-first-app.md) 的 `GreetStep` 和 `LanguagesStep` 都声明了 `greeter = Ref(Greeter)`。[组件定义](../../../flowdemo/flowdemo/greetings.py)将 `Greeter` 注册为 `greeter` 类型的 `local` 实现。

```yaml
components:
  greeter:
    default: {backend: local}
```

两个 Job 在 [default.yaml](../../../flowdemo/flowdemo/default.yaml) 中都选择 `greeter: default`。每个应用实例只启动一次该组件。每次调用 Job 都会创建独立的上下文，同一次调用中的所有 Step 共享这个上下文。

## 2. 在多个 Step 之间传递数据

`welcome` 先整理姓名，再交给共用的 `Greeter` 生成问候语。

![Normalize 分别把 ada 和 lin 转成 Ada 和 Lin。每次调用的 Welcome 都从自己的上下文读取名字，交给共享的 Greeter 生成问候语。](../../figure/steps.svg)

在 [greetings.py](../../../flowdemo/flowdemo/greetings.py) 中增加下面两个 Step，并把 `Normalize` 和 `Welcome` 加入 `__all__`。

```python
@register("normalize")
class Normalize(BaseStep):
    async def execute(self):
        ctx = self.context
        ctx.values["person"] = ctx.arguments["name"].strip().title()

@register("welcome")
class Welcome(BaseStep):
    greeter = Ref(Greeter)

    async def execute(self):
        ctx = self.context
        ctx.response.answer = self.greeter.greet(ctx.values["person"])
```

同一个实现可以声明多个名字，例如 `@register("welcome", "greet_user")`。同一类别内的名字必须唯一。若有一个名字冲突，本次声明的所有名字都不会生效。

多 Step Job 在配置中统一描述输入。把 `welcome` 合并到已有 `jobs` 下，保留 `greeter` 组件。

```yaml
jobs:
  welcome:
    enable_serve: true
    parameters:
      properties:
        name: {type: string, minLength: 1}
      required: [name]
    steps:
      - {backend: normalize}
      - {backend: welcome, greeter: default}
```

在终端 A 用 `flowdemo start` 启动更新后的应用。在终端 B 运行 `flowdemo welcome name=ada`，应得到 `Hello, Ada!`。要在 MCP 中调用，还要把 `welcome` 加入 FlowDemo 的 `service.mcp.jobs`。每次执行 Step 都会复制列表、字典等普通配置。在 `ctx.values` 中保存中间结果。通过 `Ref` 注入的组件仍然共享。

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

在构造函数里用 `bind()` 声明依赖，等依赖组件启动后再使用。

```python
@register("local")
class Reporter(BaseComponent):
    component_type = "reporter"

    def __init__(self, *, greeter, **settings):
        super().__init__(**settings)
        self.greeter = self.bind(greeter, Greeter)
```

将 `Reporter` 加入 `__all__` 后，实例配置中的 `greeter: default` 指向前面的问候组件。连接放在 `_start()` 打开，在 `_close()` 释放，后者也要能处理启动中途失败的情况。只有声明为 `optional=True` 的依赖才可以省略实例名。

[Job 与调度](02-jobs.md) · [组件依赖解析](../../../flowllm/core/graph.py) · [文档首页](../index.md)
