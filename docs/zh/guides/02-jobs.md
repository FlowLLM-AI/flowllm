# Job 与调度

[English](../../en/guides/02-jobs.md)

Job 决定应用如何执行一组 Step。[FlowDemo](../getting-started/02-first-app.md) 的 `greet` 和 `languages` 都用 `base`。选择其他后端时，先看谁来触发任务，以及调用方何时需要结果。

在终端 A 运行 `flowdemo start` 后，终端 B 可以运行 `flowdemo greet name=Flow`。下表说明哪些 Job 也支持[其他接入方式](../reference/01-api.md)。运行后面的调度服务前，先用 `flowdemo daemon stop` 释放端口。

![base 一次返回完整结果，stream 分次返回。示例中的 background 每次成功后等待 30 秒，cron 每天 09:00 执行。](../../figure/jobs.svg)

| 后端 | 触发方式 | 常见用途 | 配置 |
| --- | --- | --- | --- |
| `base` | 请求一次，返回一次 | 查询、问候 | `steps` |
| `stream` | 请求一次，逐条返回 | 增量生成文本 | `steps`，Step 调用 `emit()` |
| `background` | 调度器循环执行 | 轮询变化 | `steps`、`interval` |
| `cron` | 调度器按时间执行 | 每天生成报告 | `cron`、`cron_steps`，可加 `init_steps` |

## 请求与流式输出

`Say` 在 `base` 中返回完整文本，在 `stream` 中逐词发送。

把 Step 保存到 `messages.py`。

```python
from flowllm import BaseStep, Request, register

__all__ = ["Say"]


class Message(Request):
    text: str


@register("say")
class Say(BaseStep):
    input_model = Message

    async def execute(self):
        ctx = self.context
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
    jobs = {"say": {"steps": steps}, "words": {"backend": "stream", "steps": steps}}
    async with Chat(jobs=jobs) as app:
        print((await app.call("say", text="Hello Flow")).answer)
        async for part in app.stream("words", text="Hello Flow"):
            print(part.event, part.data)


asyncio.run(main())
```

先得到 `Hello Flow`，随后看到两条 `data` 和一条 `done`。中途停止消费时，使用 `contextlib.aclosing` 关闭迭代器，让生产任务及时退出。远程流式调用见 [SSE 格式](../reference/01-api.md)。

## 自动执行

保存为 `schedule.yaml`。

```yaml
timezone: Asia/Shanghai
jobs:
  watch:
    backend: background
    interval: 30
    lock_group: reports
    steps: [{backend: health_check_step}]
  daily:
    backend: cron
    cron: "0 9 * * *"
    lock_group: reports
    init_steps: [{backend: version_step}]
    cron_steps: [{backend: health_check_step}]
```

运行 `flowllm start config=schedule.yaml`。Worker 启动调度器后，`watch` 执行成功会等待 30 秒再运行，失败时逐步延长等待时间。`daily` 先执行初始化，成功后每天北京时间 09:00 执行 `cron_steps`。新 Worker 会重新初始化。

- 同一个 `lock_group` 内的调度执行串行进行，锁的范围是当前应用实例。
- 自动执行时输入为空对象，所用 Step 不能依赖调用者临时传参。
- 嵌入时需显式设置 `scheduler=True`。若宿主限制了 `scope`，还要允许相应的自动 Job。两个自动后端都不接受直接请求。

调度器按配置时区试算启用的日程。2 月 31 日等不可能的日期会在加载配置时报错。已过最后一次执行时间的日程显示 `completed`。调度循环异常退出时，`manage_jobs action=get` 显示 `failed`，`schedule.error` 给出异常类型。单次执行失败则查看 `last_execution`。

## 管理正在运行的 Job

用 `flowllm daemon stop` 停止原服务，在两个终端配置相同的[管理员令牌](../operations/01-deployment.md)。

```sh
flowllm start config=schedule.yaml 'presets=["operations"]' jobs.manage_jobs.enable_serve=true
```

在另一个终端用 `flowllm health_check` 确认 `answer.ready=true` 后再查询。

| 目的 | 操作 |
| --- | --- |
| 查看下次运行时间 | `flowllm manage_jobs action=get name=daily` |
| 查看最近执行 | `flowllm manage_jobs action=history name=watch limit=5` |
| 暂停或恢复 | `pause` 和 `resume` 只适用于 Cron。受管模式会保存暂停状态 |
| 重启循环 | `restart` 适用于已开启调度器的 Background Job |
| 取消一次执行 | `cancel` 需要执行 ID。流式和后台默认可取消，其余需 `cancellable=true`，初始化阶段不可取消 |

修改调度状态前先读取当前 `worker_id`，按[管理动作参数表](../reference/03-builtin-jobs.md)传入 `expected_worker_id`。结束示例时运行 `flowllm daemon stop`。

[独立任务](03-tasks.md) · [文档首页](../index.md)
