# 独立 Task

[English](../../en/concepts/tasks.md)

[News 计数](../start/news.md)可以直接随请求返回。耗时计算需要独立进程和任务 ID 时再用 Task。下面的计数器运行在一个单独的应用中。

顶层 [Task](https://github.com/agentscope-ai/ReMe/blob/app-v0.1.0/app/src/task/runner.py) 在独立进程里执行同步 Python 代码。手动运行时终端等待结果。定时执行时由内部 Job 向运行中的守护进程提交。

请在 Linux 或 macOS 上执行 Task。启动方依靠 POSIX 进程组一起停止 Task 和它创建的子进程。

## 1. 定义计数器

将代码保存到可写目录的 `counter_app.py`。子进程需要能导入此模块。手动执行和定时执行共用一个实现。

```python
import sys
import time

from flowllm import Application, BaseStep, BaseTask, Request, register
from pydantic import Field


class Count(Request):
    steps: int = Field(default=3, ge=1, le=1000)


@register("counter")
class Counter(BaseTask):
    input_model = Count
    direct = True

    def execute(self, ctx):
        for step in range(1, ctx.request.steps + 1):
            ctx.check_cancelled()
            ctx.report(step=step)
            time.sleep(0.1)
        return {"done": ctx.request.steps}


@register("count_pair")
class CountPair(BaseTask):
    input_model = Count
    direct = True

    def execute(self, ctx):
        return [ctx.run_task("counter", args=ctx.request.model_dump()) for _ in range(2)]


@register("submit_count")
class SubmitCount(BaseStep):
    input_model = Count
    requires_daemon = True

    async def execute(self, ctx):
        return await ctx.tasks.submit("counter", args=ctx.request.model_dump())


class CounterApp(Application):
    app_name = "counter"
    backends = (sys.modules[__name__],)
```

## 2. 本机直接运行

CLI 列出设置了 `direct = True` 的任务，启动子进程并等待结果。无需启动服务。标准错误输出进度，标准输出返回最终记录。

```sh
python -c 'from counter_app import CounterApp; CounterApp.cli()' task help
python -c 'from counter_app import CounterApp; CounterApp.cli()' task counter steps=2
```

确认 `result.done` 为 `2`。Ctrl+C 可停止本机任务。服务重启或关闭不影响它。

父任务可以通过 `ctx.run_task` 同步调用另一个已注册的 Task。试着在同一进程中连续运行两次计数器。

```sh
python -c 'from counter_app import CounterApp; CounterApp.cli()' task count_pair steps=2
```

父任务直接拿到每次调用的返回值。子任务各有自己的任务 ID 和目录，进度中带有 `parent_task_id`。子任务继承父任务的取消信号和调用权限，只有顶层任务拥有独立的进程和生命周期。

## 3. 通过调度提交

保存为 `counter.yaml`。本例开放 `manage_task` 以便从终端 B 查看和停止任务。用 `openssl rand -hex 32` 生成临时令牌。在两个终端分别运行 `read -rs COUNTER_TOKEN && export COUNTER_TOKEN`，粘贴同一个值后回车。

```yaml
jobs:
  count:
    expose: false
    steps:
      - backend: submit_count
  manage_task:
    expose: true
schedules:
  count_every_minute:
    job: count
    interval_seconds: 60
    params:
      steps: 100
    on_start: true
```

在终端 A 启动服务。

```sh
python -c 'from counter_app import CounterApp; CounterApp.cli()' start config=counter.yaml
```

在终端 B 连接运行中的服务。将示例中的 ID 替换为 `list` 返回的值。

```sh
python -c 'from counter_app import CounterApp; CounterApp.cli()' manage_task --url http://127.0.0.1:8080 action=list name=counter
python -c 'from counter_app import CounterApp; CounterApp.cli()' manage_task --url http://127.0.0.1:8080 action=get task_id=TASK_ID
```

`ctx.tasks.submit` 返回任务 ID。缺少守护进程时提交失败。同一时间表、同名任务和相同的校验后参数会复用尚未结束的任务。完成后下次触发获得新的 ID。可通过时间表的 `last_run.task_ids` 跟踪实际提交。

从 `list` 的 `items` 中选取 `origin.schedule_name` 为 `app.count_every_minute` 的记录，把同一项的 `task_id` 传给 `get`。运行时看 `progress.step`，结束后看 `result.done`，本例应为 `100`。关闭 `manage_task` 后，定时 Step 仍能提交任务，远程客户端将无法再通过它查看和控制任务。

## 4. 重启与关闭

![任务生命周期](../../figure/task-lifecycle.svg)

工作进程重启不会终止托管任务。守护进程退出时结束它管理的进程。新的守护进程不接管旧进程。长操作之间应检查是否取消，并且只发布完整结果。在启动目录运行下列命令停止示例。

```sh
python -c 'from counter_app import CounterApp; CounterApp.cli()' daemon stop
```

在两个终端执行 `unset COUNTER_TOKEN`。

[管理任务](../reference/builtin-jobs.md) · [部署](../guide/deployment.md)
