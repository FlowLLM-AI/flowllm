# Independent tasks

[中文](../../zh/guides/03-tasks.md)

Use a task when the application should return an ID immediately and keep working in a separate process. The daemon supervises that process, so a worker restart can leave the computation running.

## 1. Run the counter example

[Counter](../../../tests/integration/sample_app.py) reports progress every 0.1 seconds. Start in the repository root with port 8080 free. Set the same [`FLOWLLM_TOKEN`](../operations/01-deployment.md) in both terminals.

**Terminal A** · Start the sample service

```sh
PYTHONPATH=tests/integration python -c 'from sample_app import Sample
from flowllm import run_cli
run_cli(Sample)' start jobs.manage_task.enable_serve=true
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

The default is `direct=False`. Only task types that opt into direct submission accept `manage_task action=submit`. Use `async with ctx.component(kind, name)` inside the task process to open its own dependencies. Keep live clients and running objects out of task arguments.

## 3. Submit from an application step

To check business rules before submission, use the framework’s `daemon_client` from a step in a managed application. Export the step below from `steps.py`, include `steps` in the application’s `modules`, set `daemon_client: default` in its configuration, and reuse the same `request_key` for attempts to submit the same work.

```python
from flowllm import BaseStep, Ref, Request, register
from flowllm.components import DaemonClient

__all__ = ["SubmitCounter"]

class Submit(Request):
    request_key: str

@register("submit_counter")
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

The [sample app](../../../tests/integration/sample_app.py) registers this step with `@register("submit_counter")`. First stop the service from section 1 with `flowllm daemon stop workspace_dir=.sample` in the repository root. Save this configuration as `counter.yaml` at the repository root.

```yaml
jobs:
  submit_counter:
    enable_serve: true
    requires_auth: true
    steps: [{backend: submit_counter, daemon_client: default}]
  manage_task:
    enable_serve: true
```

Start the service in terminal A with that configuration.

```sh
PYTHONPATH=tests/integration python -c 'from sample_app import Sample
from flowllm import run_cli
run_cli(Sample)' start config=counter.yaml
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

For tasks requiring confirmation, set `reconcile = True` on the task class. After the task reaches a terminal state, persist the business outcome first. Then have the responsible step call `await self.daemon_client.acknowledge(task_id, caller=ctx.caller)`. Non-admin callers can acknowledge only their own tasks. This releases cleanup protection. Unacknowledged records are retained.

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
