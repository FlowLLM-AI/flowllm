# Independent tasks

[中文](../../zh/guides/03-tasks.md)

Use a task when the application should return an ID immediately and keep working in a separate process. The daemon supervises that process, so a worker restart can leave the computation running.

## 1. Run the counter example

[Counter](../../../tests/integration/sample_app.py) reports progress every 0.1 seconds. Start in the repository root with port 8080 free. Set the same [`FLOWLLM_TOKEN`](../operations/01-deployment.md) in both terminals.

**Terminal A** · Start the sample service

```sh
PYTHONPATH=tests/integration python -c 'from sample_app import Sample
from flowllm import run_cli
run_cli(Sample)' start workspace.instance=sample-demo jobs.manage_task.exposure=http
```

**Terminal B** · Submit a task

Run from the repository root. The CLI connects to `http://127.0.0.1:8080` by default. Run `unset FLOWLLM_URL` if a previous example pointed to a different server.

```sh
flowllm manage_task action=types
REQUEST_KEY="count-$(python -c 'import uuid; print(uuid.uuid4().hex)')"
TASK_ID=$(flowllm manage_task action=submit name=counter 'args={"steps":300}' request_key="$REQUEST_KEY" \
  | python -c 'import json, sys; print(json.load(sys.stdin)["answer"]["task_id"])')
echo "$TASK_ID"
flowllm manage_task action=list name=counter
```

The command saves `answer.task_id` in `TASK_ID`. Continue in the same terminal. To retry the submission, reuse `REQUEST_KEY`.

```sh
flowllm manage_task action=get task_id="$TASK_ID"
flowllm manage_task action=logs task_id="$TASK_ID"
```

Submission confirms acceptance. Check `progress.step` while running and `result.done` after success. Use a new `request_key` for each new task.

## 2. Write a task

Define `Counter` in an importable `tasks.py`. Use `from . import tasks` in the application entry point and include `tasks` in `modules` so the task process can load the same implementation.

```python
import asyncio
from flowllm import BaseTask, Request, register
from pydantic import Field

__all__ = ["Counter"]

class Count(Request):
    steps: int = Field(default=30, ge=1, le=1000)

@register("counter")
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
```

`direct=True` allows manual submission. Declare integer `cpu` and `gpu` units per task, and set daemon capacities. Use `await ctx.component(kind, name)` to reuse a component until task exit. The task owns `ctx.task_dir` under `tasks/<type>/<id>`. Declare required business environment names in `BaseTask.env`. Service tokens and the web password are excluded.

## 3. Submit from an application step

The [sample](../../../tests/integration/sample_app.py) submits work through `ctx.tasks`. The framework binds the caller and execution. Stop the first example with `flowllm daemon stop workspace.root=.sample workspace.instance=sample-demo`. Save this deployment as `counter.yaml`.

```python
@register("submit_counter")
class SubmitCounter(BaseStep):
    input_model = Submit

    async def execute(self, ctx):
        ctx.response.answer = await ctx.tasks.submit(
            "counter", args={"steps": 30}, request_key=ctx.request.request_key
        )
```

```yaml
workspace: {instance: sample-demo}
jobs:
  submit_counter:
    exposure: http
    effect: submit
    tasks: [counter]
    steps: [{backend: submit_counter}]
  manage_task: {exposure: http}
```

```sh
PYTHONPATH=tests/integration python -c 'from sample_app import Sample
from flowllm import run_cli
run_cli(Sample)' start --config counter.yaml
```

Set the same `FLOWLLM_TOKEN` in terminal B. Use the framework CLI to request a skill from the running service. The resulting `skills/sample/SKILL.md` lists `submit_counter` and any authorized management jobs.

```sh
flowllm health_check
flowllm build_skill language=en --output skills/sample/SKILL.md
```

The guide uses the application name `sample` as its command. This example has no installed `sample` executable. For remote calls, use `flowllm` with the same job name and arguments.

```sh
REQUEST_KEY="count-$(python -c 'import uuid; print(uuid.uuid4().hex)')"
TASK_ID=$(flowllm submit_counter request_key="$REQUEST_KEY" \
  | python -c 'import json, sys; print(json.load(sys.stdin)["answer"]["task_id"])')
flowllm manage_task action=get task_id="$TASK_ID"
```

For tasks requiring confirmation, set `reconcile = True` on the task class. After the task reaches a terminal state, persist the business outcome first. Then have the responsible step call `await ctx.tasks.acknowledge(task_id)`. Non-admin callers can acknowledge only their own tasks. This releases cleanup protection. Unacknowledged records are retained.

Use a job with `effect: manage` and permission to get that task. A task client also supports `get`, `stop` and `retry` within the caller’s management permissions.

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

When finished, run `flowllm daemon stop workspace.root=.sample workspace.instance=sample-demo` in the same workspace. The daemon waits for running tasks to exit before shutting down.

[Management parameters](../reference/03-builtin-jobs.md) · [Process model](../operations/01-deployment.md) · [Documentation](../index.md)
