# Jobs and scheduling

[中文](../../zh/guides/02-jobs.md)

Who starts the work? Does the caller need results as the job runs?

![A base job returns one answer and a stream sends chunks. In these examples the background job waits 30 seconds between runs and the cron job runs daily at 09:00.](../../figure/jobs.svg)

| Backend | Trigger | Example | Configuration |
| --- | --- | --- | --- |
| `base` | One request, one response | Lookups and greetings | `steps` |
| `stream` | One request, incremental responses | Generate text in chunks | `steps` with a step that calls `emit()` |
| `background` | Scheduler loop | Poll for changes | `steps`, `interval` |
| `cron` | Scheduled time | Generate a daily report | `cron` and `cron_steps` with optional `init_steps` |

## Requests and streaming

Run this standalone Python example. The same step returns the full text in a regular job and emits one word at a time in a streaming job.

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

Expect `Hello Flow`, followed by two `data` events and a `done` event. If you stop reading early, close the iterator with `contextlib.aclosing` so the producer can exit promptly. For remote streaming, see [SSE format](../reference/01-api.md).

## Automatic execution

Save this configuration as `schedule.yaml`. It uses built-in steps that take no arguments to demonstrate scheduling. Replace them with your own steps in an application.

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
- Set `scheduler=True` explicitly when embedding. Neither automatic backend accepts direct requests.

## Manage running jobs

If the example is still running, stop it with `flowllm daemon stop`. Configure the same administrator token in both terminals as described in [Deployment](../operations/01-deployment.md). Restart the example with the operations preset and publish `manage_jobs`.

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
