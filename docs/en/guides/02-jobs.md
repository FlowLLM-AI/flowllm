# Jobs and scheduling

[中文](../../zh/guides/02-jobs.md)

A job defines how the application runs a set of steps. [FlowDemo](../getting-started/02-first-app.md) uses `base` for `greet` and `languages`. For larger workloads, choose a backend based on who starts the job and when the caller needs results.

Run `flowdemo start` in terminal A and `flowdemo greet name=Flow` in terminal B. See which backends support the [other interfaces](../reference/01-api.md). Before starting the scheduler example, free the port with `flowdemo daemon stop`.

![A base job returns one answer and a stream sends chunks. In these examples the background job waits 30 seconds between runs and the cron job runs daily at 09:00.](../../figure/jobs.svg)

| Backend | Trigger | Example | Configuration |
| --- | --- | --- | --- |
| `base` | One request, one response | Lookups and greetings | `steps` |
| `stream` | One request, incremental responses | Generate text in chunks | `steps` with a step that calls `emit()` |
| `background` | Scheduler loop | Poll for changes | `steps`, `interval` |
| `cron` | Scheduled time | Generate a daily report | `cron` and `cron_steps` with optional `init_steps` |

## Requests and streaming

`Say` returns the full text for `base` and emits one word at a time for `stream`.

Save the step in `messages.py`.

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

Create `chat.py` alongside it and run `python chat.py`.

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

Expect `Hello Flow`, followed by two `data` events and a `done` event. If you stop reading early, close the iterator with `contextlib.aclosing` so the producer can exit promptly. For remote streaming, see [SSE format](../reference/01-api.md).

## Automatic execution

Save as `schedule.yaml`.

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

Run `flowllm start config=schedule.yaml`. Once the worker starts scheduling, `watch` waits 30 seconds after a successful run and backs off after failures. The `daily` job initializes first. After successful initialization, it runs `cron_steps` every day at 09:00 Beijing time. A new worker initializes the job again.

- Scheduled executions in one `lock_group` run serially within an application instance.
- Automatic runs receive an empty input object. Their steps cannot require arguments from a caller.
- When embedding, set `scheduler=True` and include each automatic job in the host’s `scope` if restricted. Automatic jobs cannot be called directly.

The scheduler checks enabled calendars in the configured time zone. Impossible dates such as February 31 fail configuration. A schedule with no remaining dates reports `completed`. If the scheduling loop exits with an exception, `manage_jobs action=get` reports `failed` and the exception type in `schedule.error`. Inspect `last_execution` for failures of individual runs.

## Manage running jobs

Stop the previous service with `flowllm daemon stop`. Set the same [administrator token](../operations/01-deployment.md) in both terminals.

```sh
flowllm start config=schedule.yaml 'presets=["operations"]' jobs.manage_jobs.enable_serve=true
```

In another terminal, check `flowllm health_check` and wait for `answer.ready=true`.

| Goal | Operation |
| --- | --- |
| Check the next run | `flowllm manage_jobs action=get name=daily` |
| Inspect recent runs | `flowllm manage_jobs action=history name=watch limit=5` |
| Pause or resume | `pause` and `resume` apply only to cron jobs. Managed mode persists the pause state. |
| Restart a loop | `restart` works for a background job with scheduling enabled |
| Cancel one execution | `cancel` requires an execution ID. Stream and background jobs allow cancellation by default. Others require `cancellable=true`. Initialization cannot be cancelled. |

Read the current `worker_id` before changing scheduler state. Supply `expected_worker_id` as described in the [management action reference](../reference/03-builtin-jobs.md). Run `flowllm daemon stop` when finished.

[Independent tasks](03-tasks.md) · [Documentation](../index.md)
