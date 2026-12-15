# Independent tasks

[中文](../../zh/guides/03-tasks.md)

Register a task when a long computation needs to survive a worker restart. The worker accepts the request, the daemon manages the queue, and each task runs in its own Python process.

## 1. Run the counter example

The [Counter](../../../tests/integration/sample_app.py) reports progress every 0.1 seconds. Run the commands from the repository root in an environment with FlowLLM installed and port 8080 free. Set the same private `FLOWLLM_TOKEN` in both terminals as described in [Deployment](../operations/01-deployment.md). This example enables only task management among the management tools.

Start the sample application in terminal A. The `sample_app` module lives in the repository’s integration tests.

```sh
PYTHONPATH=tests/integration python -c 'from sample_app import Sample
from flowllm import run_cli
run_cli(Sample)' start jobs.manage_task.enable_serve=true
```

Use the remote CLI in terminal B. Here `flowllm` acts as an HTTP client.

```sh
flowllm manage_task action=types
flowllm manage_task action=submit name=counter 'args={"steps":300}' request_key=count-1
flowllm manage_task action=list name=counter
```

Replace the placeholder below with `answer.task_id` from the submission response.

```sh
TASK_ID='replace-with-returned-task-id'
flowllm manage_task action=get task_id="$TASK_ID"
flowllm manage_task action=logs task_id="$TASK_ID"
```

Successful submission means the daemon accepted the work. Use a new `request_key` to start another counter. Repeating `count-1` with the same arguments returns the original task. Check `progress.step` while `state=running` and read `result.done` after `state=succeeded`. Progress and logs are stored separately. Use `logs` to read process output.

## 2. Write a task

Define the task in an importable application module and pass the registration function to `AppSpec`. This short loop demonstrates progress reporting and cooperative cancellation.

```python
import asyncio
from flowllm import BaseTask, Request
from pydantic import Field


class Count(Request):
    steps: int = Field(default=30, ge=1, le=1000)


class Counter(BaseTask):
    input_model = Count
    direct = True
    retryable = True

    async def run(self, ctx, args):
        for step in range(args.steps):
            ctx.check_cancelled()
            ctx.report(step=step)
            await asyncio.sleep(0.1)
        return {"done": True}


def register(registry):
    registry.register("task", "counter", Counter)
```

The default is `direct=False`. Only task types that opt into direct submission accept `manage_task action=submit`. Use `async with ctx.component(kind, name)` inside the task process to open its own dependencies. Keep live clients and running objects out of task arguments.

## 3. Submit from an application step

To check business rules before submission, use the framework’s `daemon_client` from a step in a managed application. Register the step below, set `daemon_client: default` in its configuration, and reuse the same `request_key` for attempts to submit the same work.

```python
from flowllm import BaseStep, Ref, Request
from flowllm.components import DaemonClient


class Submit(Request):
    request_key: str


class SubmitCounter(BaseStep):
    input_model = Submit
    daemon_client = Ref(DaemonClient)

    async def execute(self):
        ctx = self.context
        ctx.response.answer = await self.daemon_client.submit(
            "counter", {"steps": 30}, ctx.request.request_key, caller=ctx.caller
        )
```

Only instances connected to a daemon provide this component. When a step submits work, the framework adds the task ID to the calling job’s `metadata.task_ids` for tracing.

## 4. Handle duplicate requests and interruptions

![A task moves from queued to starting and running. It can succeed, fail, or be cancelled. Stopping a queued task skips execution. Retrying an eligible failure creates a new task ID.](../../figure/task-lifecycle.svg)

| Situation | Action |
| --- | --- |
| Connection lost after submission | Retry as the same caller with the same key, type, and arguments. Check `reused`. Different input under the same key causes a conflict. |
| You need to stop a task | Run `flowllm manage_task action=stop task_id="$TASK_ID"` and check the final state |
| Task failed | Only `failed` tasks with a retryable type and a matching runtime snapshot support `retry`. A new key creates a new ID and `retry_of` points to the old task. |
| Worker restarted | Query the original ID. Compare the PID and progress as in the [process restart test](../../../tests/integration/test_restart.py). |
| Daemon crashed or the machine restarted | For `unknown` or `lost`, verify the actual outcome before resubmitting |
| Clean up history | Preview eligible records with `flowllm manage_task action=cleanup retention_days=7`. The default is `dry_run=true`. Active tasks and records awaiting confirmation are protected. |

When finished, run `flowllm daemon stop workspace_dir=.sample` in the same workspace. The daemon waits for running tasks to exit before shutting down.

[Management parameters](../reference/03-builtin-jobs.md) · [Process model](../operations/01-deployment.md) · [Documentation](../index.md)
