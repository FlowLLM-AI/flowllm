# Independent tasks

[中文](../../zh/concepts/tasks.md)

For a quick [News count](../start/news.md), let the original request return the answer. Use a task for longer CPU work when you need an independent process and a task ID. The counter below runs in its own application.

A top-level [Task](https://github.com/agentscope-ai/ReMe/blob/app-v0.1.0/app/src/task/runner.py) runs synchronous Python in a separate process. A manual invocation waits for the result in your terminal. Scheduled work is submitted by an internal Job to the running daemon.

Run Tasks on Linux or macOS. The launcher uses POSIX process groups to stop a Task and its children together.

## 1. Define a counter

Save as `counter_app.py` in a writable directory. The module must be importable by the child process. The same registered implementation works in both paths.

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

## 2. Run a task locally

The CLI lists tasks with `direct = True`. It starts a child process and waits for the result. No service is required. The command prints progress to standard error and the final record to standard output.

```sh
python -c 'from counter_app import CounterApp; CounterApp.cli()' task help
python -c 'from counter_app import CounterApp; CounterApp.cli()' task counter steps=2
```

Check `result.done` for `2`. Pressing Ctrl+C stops the local task. A service restart or shutdown does not affect it.

A parent can call another registered task synchronously with `ctx.run_task`. Try running the same counter twice in one process.

```sh
python -c 'from counter_app import CounterApp; CounterApp.cli()' task count_pair steps=2
```

The parent receives each return value directly. Each child gets a separate task ID and directory. Progress includes `parent_task_id`. The children share the parent’s cancellation signal and run under its access rules. Only the top-level task has an independent process and lifecycle.

## 3. Submit from a schedule

Save as `counter.yaml`. This example publishes `manage_task` so terminal B can inspect and stop tasks. Generate a temporary token with `openssl rand -hex 32`. Run `read -rs COUNTER_TOKEN && export COUNTER_TOKEN` in both terminals, paste the same value and press Enter.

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

In terminal A start the service.

```sh
python -c 'from counter_app import CounterApp; CounterApp.cli()' start config=counter.yaml
```

In terminal B, use the running service’s address and the ID from `list`.

```sh
python -c 'from counter_app import CounterApp; CounterApp.cli()' manage_task --url http://127.0.0.1:8080 action=list name=counter
python -c 'from counter_app import CounterApp; CounterApp.cli()' manage_task --url http://127.0.0.1:8080 action=get task_id=TASK_ID
```

`ctx.tasks.submit` returns a task ID. A submission without a daemon fails. The same schedule, task name and validated parameters reuse a matching unfinished task. A later tick after completion gets a new ID. Use the schedule’s `last_run.task_ids` to trace submissions.

In the `items` returned by `list`, find `origin.schedule_name` equal to `app.count_every_minute`. Pass that item’s `task_id` to `get`. Inspect `progress.step` while running and `result.done` on completion. Expect `100` here. Hiding `manage_task` prevents remote inspection and control through that job. The scheduled Step can still submit tasks.

## 4. Restarts and shutdown

![Task lifecycle](../../figure/task-lifecycle.svg)

A worker restart leaves managed tasks running. A daemon exit ends its managed processes. A new daemon does not resume old processes. Tasks should check for cancellation around long operations and publish complete outputs only. Stop the demo in its launch directory.

```sh
python -c 'from counter_app import CounterApp; CounterApp.cli()' daemon stop
```

Run `unset COUNTER_TOKEN` in both terminals.

[Manage tasks](../reference/builtin-jobs.md) · [Deployment](../guide/deployment.md)
