# Jobs and schedules

[中文](../../zh/concepts/jobs.md)

Use the [reference app](../guide/machine.md) for a single metrics snapshot. For a scheduled sample, the scheduler needs an enabled job. External visibility is a separate choice. A schedule can invoke an internal job without publishing the host’s metrics.

A Job executes an ordered list of Steps. It accepts one request and returns one response. A client that wants progress can stream the same job.

![One job supports direct calls, streaming, intervals and cron](../../figure/jobs.svg)

## Requests and streaming

Save this module as `messages.py`. `emit` sends a progress item when the client listens for events. The Step always returns a final answer.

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

Save the following as `chat.py` next to it and run `python chat.py`.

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

Expect `Hello Flow`, two `data` events and a `done` event with the complete response. HTTP clients choose [SSE](../reference/interfaces.md) with the request header. MCP receives the final result. A disconnected client cancels ongoing work by default. Set `cancel_on_disconnect: false` to keep a job running until the worker stops or the work finishes. A submitted daemon task has its own lifetime.

## Schedule an existing job

Save as `timer.yaml`. Run `flowdemo config explain config=timer.yaml --path schedules.hello` and look for `hello` under `schedules`. Start with `flowdemo start config=timer.yaml`. The scheduler runs `greet` at startup and once a minute thereafter. No client receives the scheduled greeting.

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

If you configured a token and started with `jobs.manage_jobs.expose=true` as described in [deployment](../guide/deployment.md), run `flowdemo manage_jobs action=get name=greet` in terminal B. Find the schedule with `full_name` set to `app.hello` and check `last_run.success` and `next_run_at`. Finish with `flowdemo daemon stop config=timer.yaml` in the launch directory.

Use `cron: "0 9 * * *"` with `timezone: Asia/Shanghai` in place of `interval_seconds` for a daily 09:00 run. A named `on_start` selects another job for initialization. Omitting `on_start` skips the extra run. Setting `enabled: false` on the schedule suppresses both startup and future runs. To keep a job callable only by internal code and the scheduler, set `expose: false` on the job.

## Trigger a job with an event

An event can wake a schedule in the same process. Run the following Python example with FlowDemo installed. A `visitor.arrived` event opens a 0.1-second window. Notifications within the window trigger one greeting. The handler observes the successful job and the script prints `Greeting completed`.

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

Events are local to the running process. For a component-owned listener, subscribe in `_start()` and call the returned unsubscribe function in `_close()`. If a missed notification matters, persist the underlying work and add `interval_seconds` or `cron` to check for it periodically.

## Branches and parallel steps

A Step can store a routing key in `ctx.values`. A `switch` selects one matching case and falls back to `default`. Missing routing keys fail the job. Each `parallel` branch receives separate intermediate values and metadata. Write different keys so the framework can merge the results. Use a final Step to assemble the answer.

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

The backend names above illustrate how to assemble an application’s own Steps. Keep necessary retries in the specific Step or component that can safely repeat the operation.
