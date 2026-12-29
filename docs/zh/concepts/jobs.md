# Job 和调度

[English](../../en/concepts/jobs.md)

[参考应用](../guide/machine.md)可以按请求查询主机快照。要改为定时采样，需要启用对应 Job。是否允许外部调用单独决定，调度器可以执行内部 Job，无需公开主机指标。

一个 Job 按顺序执行一组 Step，接收一份请求，返回一份响应。需要查看进度的客户端可以流式调用同一个 Job。

![一个任务支持直接调用、流式接收和定时触发](../../figure/jobs.svg)

## 请求与流式输出

把以下模块保存为 `messages.py`。客户端订阅事件时，`emit` 发送一条进度。Step 始终返回最终答案。

```python
from flowllm import BaseStep, Request, register


class Message(Request):
    text: str


@register("say")
class Say(BaseStep):
    input_model = Message

    async def execute(self, ctx):
        for word in ctx.request.text.split():
            await ctx.emit(word)
        return ctx.request.text
```

在同一目录将下列代码保存为 `chat.py`，运行 `python chat.py`。

```python
import asyncio

from flowllm import Application
import messages


class Chat(Application):
    app_name = "chat"
    backends = (messages,)


async def main():
    jobs = {"say": {"steps": [{"backend": "say"}]}}
    async with Chat(jobs=jobs) as app:
        print((await app.call("say", text="Hello Flow")).answer)
        async for part in app.stream("say", text="Hello Flow"):
            print(part.event, part.data)


asyncio.run(main())
```

程序先打印 `Hello Flow`，再收到两条 `data` 和一条携带完整响应的 `done`。HTTP 客户端通过请求头选择 [SSE](../reference/interfaces.md)，MCP 获取最终结果。客户端断开后默认取消执行。使用 `cancel_on_disconnect: false` 可继续运行直到任务完成或工作进程停止。已提交给守护进程的 Task 有独立的生命周期。

## 为已有 Job 配置调度

保存为 `timer.yaml`。运行 `flowdemo config explain config=timer.yaml --path schedules.hello`，确认 `schedules` 中有 `hello`。再运行 `flowdemo start config=timer.yaml`。调度器启动时执行一次 `greet`，之后每分钟执行一次。问候结果不会打印到客户端。

```yaml
extends:
  - default
schedules:
  hello:
    job: greet
    params:
      name: Flow
    interval_seconds: 60
    on_start: true
```

如果已按[部署指南](../guide/deployment.md)配置令牌并在启动时开放 `jobs.manage_jobs.expose=true`，可在终端 B 执行 `flowdemo manage_jobs action=get name=greet`。查找 `full_name` 为 `app.hello` 的时间表，检查 `last_run.success` 和 `next_run_at`。结束后在启动目录执行 `flowdemo daemon stop config=timer.yaml`。

每天北京时间 09:00 运行时，把 `interval_seconds` 换成 `cron: "0 9 * * *"` 和 `timezone: Asia/Shanghai`。`on_start` 也可指定另一个启动任务。省略时不额外执行。时间表的 `enabled: false` 同时关闭启动和后续调度。只允许内部和调度调用的 Job 使用 `expose: false`。

## 用事件触发 Job

内部事件可唤醒当前进程里的时间表。安装 FlowDemo 后运行下面这段 Python。收到 `visitor.arrived` 后，调度器等待 0.1 秒，把这段时间内的多次通知合成一次问候。事件处理函数确认 `greet` 成功后，程序输出 `Greeting completed`。

```python
import asyncio
from flowdemo import FlowDemo


async def main():
    done = asyncio.Event()

    async def observed(event):
        if event.origin.get("job") == "greet":
            done.set()

    schedule = {"job": "greet", "wake_on": "visitor.arrived", "coalesce_seconds": 0.1}
    async with FlowDemo(scheduler=True, schedules={"welcome": schedule}) as app:
        unsubscribe = app.events.subscribe("job.succeeded", observed)
        try:
            app.events.publish("visitor.arrived")
            await asyncio.wait_for(done.wait(), timeout=2)
            print("Greeting completed")
        finally:
            unsubscribe()


asyncio.run(main())
```

事件只在当前进程内传递。监听器只在组件运行期间有效时，在组件的 `_start()` 里订阅，保存并在 `_close()` 里调用取消订阅函数。需要找回漏掉的通知时，将业务数据持久化，并用 `interval_seconds` 或 `cron` 定期复查。

## 分支与并行步骤

Step 可把路由字段写入 `ctx.values`。`switch` 匹配一个分支，未匹配时使用 `default`，缺少路由字段会报错。`parallel` 的每个分支获得独立的中间值和元数据。各分支写入不同键，完成后由框架合并。最后加一步汇总答案。

```yaml
steps:
  - backend: classify
  - switch: format
    cases:
      report:
        - parallel:
            - backend: load_prices
            - backend: load_news
        - backend: summarize
    default:
      - backend: reply
```

这些后端名用于说明自定义 Step 的组合方式。只在明确可安全重复执行的 Step 或组件中处理重试。
