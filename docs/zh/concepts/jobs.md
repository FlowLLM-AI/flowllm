# Job 与调度

[English](../../en/concepts/jobs.md)

Job 有 `json` 和 `stream` 两种返回方式。调度器用指定参数和身份触发 JSON Job，同一个 Job 也可以手动调用。

![Jobs](../../figure/jobs.svg)

## 请求与流式输出

`Say` 在 `json` 中返回完整文本，在 `stream` 中逐词发送。

把 Step 保存到 `messages.py`。

```python
from flowllm import BaseStep, Request, register

__all__ = ["Say"]


class Message(Request):
    text: str


@register("say")
class Say(BaseStep):
    input_model = Message

    async def execute(self, ctx):
        if ctx.queue is None:
            ctx.response.answer = ctx.request.text
        else:
            for word in ctx.request.text.split():
                await ctx.emit(word)
```

在同一目录创建 `chat.py`，执行 `python chat.py`。

```python
import asyncio

import messages
from flowllm import Application, AppSpec


class Chat(Application):
    spec = AppSpec("chat", "1.0")
    modules = (messages,)


async def main():
    steps = [{"backend": "say"}]
    jobs = {"say": {"steps": steps}, "words": {"mode": "stream", "steps": steps}}
    async with Chat(jobs=jobs) as app:
        print((await app.call("say", text="Hello Flow")).answer)
        async for part in app.stream("words", text="Hello Flow"):
            print(part.event, part.data)


asyncio.run(main())
```

先得到 `Hello Flow`，随后看到两条 `data` 和一条 `done`。中途停止消费时，使用 `contextlib.aclosing` 关闭迭代器，让生产任务及时退出。远程流式调用见 [SSE 格式](../reference/interfaces.md)。

## 为已有 Job 配置调度

定时器负责触发已有的 JSON Job。下面两个定时器共用 `health_check`，一个每 30 秒运行一次，另一个每天上海时间 9 点运行。

```yaml
presets: [operations]
jobs:
  manage_jobs: {exposure: http}
schedules:
  watch:
    job: health_check
    interval: 30
    lock_group: reports
  daily:
    job: health_check
    cron: "0 9 * * *"
    timezone: Asia/Shanghai
    init_job: version
    overlap: skip
    misfire: skip
    lock_group: reports
```

保存为 `app.yaml`。两边终端设置同一管理员令牌，一边执行 `flowllm start --config app.yaml`，另一边执行 `flowllm manage_jobs action=get name=health_check`。返回的 `schedules` 数组列出状态、下次执行时间、错误和跳过次数。

固定间隔以秒为单位，启动后立即执行一次。Cron 使用指定时区，初始化失败后延迟重试。每个定时器串行执行，同组忙时默认跳过，`overlap: wait` 可改成等待。定时器落后时可设 `misfire: latest` 补最近一次。同组锁仅在当前 Worker 有效。`params` 指定输入，`role` 限定权限。

`pause`、`resume` 和 `restart` 作用于指定 Job 的全部定时器。暂停后仍然能手动调用，受管模式会保存暂停标记。`cancel` 只取消一次执行。参见[管理动作](../reference/builtin-jobs.md)。
