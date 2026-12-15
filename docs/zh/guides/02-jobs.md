# Job 与调度

[English](../../en/guides/02-jobs.md)

先问两个问题。谁触发执行？调用方是否需要边执行边收到结果？

![base 一次返回完整结果，stream 分次返回。示例中的 background 每次成功后等待 30 秒，cron 每天 09:00 执行。](../../figure/jobs.svg)

| 后端 | 触发方式 | 常见用途 | 配置 |
| --- | --- | --- | --- |
| `base` | 请求一次，返回一次 | 查询、问候 | `steps` |
| `stream` | 请求一次，逐条返回 | 增量生成文本 | `steps`，Step 调用 `emit()` |
| `background` | 调度器循环执行 | 轮询变化 | `steps`、`interval` |
| `cron` | 调度器按时间执行 | 每天生成报告 | `cron`、`cron_steps`，可加 `init_steps` |

## 请求与流式输出

下面是可独立运行的 Python 示例。同一个 Step 在普通 Job 中返回完整文本，在流式 Job 中逐词发送。

```python
import asyncio
from flowllm import Application, AppSpec, BaseStep, Request


class Message(Request):
    text: str


class Say(BaseStep):
    input_model = Message

    async def execute(self):
        ctx = self.context
        if ctx.queue is None:
            ctx.response.answer = ctx.request.text
        else:
            for word in ctx.request.text.split():
                await ctx.emit(word)


def register(registry):
    registry.register("step", "say", Say)


class Chat(Application):
    spec = AppSpec("chat", Application.spec.version, register=register)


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

把以下内容保存为 `schedule.yaml`。示例用无参数的内置 Step 验证调度，实际应用可替换为自己的 Step。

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
- 嵌入模式需显式设置 `scheduler=True`。两个自动后端都不接受直接请求。

## 管理正在运行的 Job

若上一示例仍在运行，先执行 `flowllm daemon stop`。按[部署指南](../operations/01-deployment.md)在两个终端配置相同的管理员令牌，重新启动示例时选用运维预设并开放 `manage_jobs`。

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
