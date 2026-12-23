# Jobs and scheduling

[中文](../../zh/concepts/jobs.md)

A job has one response mode, `json` or `stream`. A schedule invokes a JSON job with its own parameters and identity. You can call that job manually too.

![Jobs](../../figure/jobs.svg)

## Requests and streaming

`Say` returns the full text for `json` and emits one word at a time for `stream`.

Save the step in `messages.py`.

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
    jobs = {"say": {"steps": steps}, "words": {"mode": "stream", "steps": steps}}
    async with Chat(jobs=jobs) as app:
        print((await app.call("say", text="Hello Flow")).answer)
        async for part in app.stream("words", text="Hello Flow"):
            print(part.event, part.data)


asyncio.run(main())
```

Expect `Hello Flow`, followed by two `data` events and a `done` event. If you stop reading early, close the iterator with `contextlib.aclosing` so the producer can exit promptly. For remote streaming, see [SSE format](../reference/interfaces.md).

## Schedule an existing job

A schedule triggers an existing JSON job. Here two timers share `health_check`. One runs every 30 seconds and the other at 09:00 in Shanghai.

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

Save as `app.yaml`. Set the same administrator token in both terminals. Start with `flowllm start --config app.yaml`, then call `flowllm manage_jobs action=get name=health_check`. The `schedules` array shows state, next run, errors and skipped ticks.

Intervals are in seconds and start immediately. Cron uses the selected time zone. Initialization retries with backoff. Each timer runs one invocation at a time. A busy lock group skips a tick by default or waits with `overlap: wait`. `misfire: latest` runs the latest missed tick when a timer falls behind. The lock belongs to one worker. Use `params` and `role` to limit input and permissions.

`pause`, `resume` and `restart` affect all timers for the named job. Pausing keeps manual calls available. Managed mode persists pauses. `cancel` selects one active execution. See [management actions](../reference/builtin-jobs.md).
