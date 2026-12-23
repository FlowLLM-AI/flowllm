# 独立任务

[English](../../en/guides/03-tasks.md)

当应用需要先返回任务 ID，再继续执行耗时计算时，可以提交 Task。Daemon 单独管理 Task 进程，Worker 重启时计算可以继续。

## 1. 运行计数示例

[Counter](../../../tests/integration/sample_app.py) 每 0.1 秒上报一次进度。在仓库根目录运行，确保 8080 端口空闲。两个终端使用相同的 [`FLOWLLM_TOKEN`](../operations/01-deployment.md)。

**终端 A** · 启动示例服务

```sh
PYTHONPATH=tests/integration python -c 'from sample_app import Sample
from flowllm import run_cli
run_cli(Sample)' start workspace.instance=sample-demo jobs.manage_task.exposure=http
```

**终端 B** · 提交任务

在仓库根目录执行。框架 CLI 默认向 `http://127.0.0.1:8080` 发送请求。若之前设置过其他地址，先执行 `unset FLOWLLM_URL`。

```sh
flowllm manage_task action=types
REQUEST_KEY="count-$(python -c 'import uuid; print(uuid.uuid4().hex)')"
TASK_ID=$(flowllm manage_task action=submit name=counter 'args={"steps":300}' request_key="$REQUEST_KEY" \
  | python -c 'import json, sys; print(json.load(sys.stdin)["answer"]["task_id"])')
echo "$TASK_ID"
flowllm manage_task action=list name=counter
```

提交命令将 `answer.task_id` 存到 `TASK_ID`。在同一终端继续查询。重试同一次提交时沿用原来的 `REQUEST_KEY`。

```sh
flowllm manage_task action=get task_id="$TASK_ID"
flowllm manage_task action=logs task_id="$TASK_ID"
```

提交成功只表示已受理。运行中查看 `progress.step`，完成后读取 `result.done`。每次新建任务需更换 `request_key`。

## 2. 开发自己的 Task

把 `Counter` 放在可导入的 `tasks.py` 中，在应用入口 `from . import tasks`，将 `tasks` 加入应用的 `modules`，这样独立任务进程也能加载相同的实现。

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

`direct=True` 允许手动提交。任务以整数声明 `cpu`、`gpu` 需求，Daemon 配置对应容量。用 `await ctx.component(kind, name)` 获取组件，同一任务内可复用，任务结束时统一关闭。`ctx.task_dir` 对应 `tasks/<类型>/<ID>`。在 `BaseTask.env` 声明需要的业务环境变量名。服务令牌和页面密码不会传入任务。

## 3. 通过业务 Step 提交

[示例应用](../../../tests/integration/sample_app.py) 通过 `ctx.tasks` 提交，框架自动绑定调用者和本次执行。先用 `flowllm daemon stop workspace.root=.sample workspace.instance=sample-demo` 停止上个示例，再把配置保存成 `counter.yaml`。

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

终端 B 设置相同的 `FLOWLLM_TOKEN`。用框架 CLI 向该服务请求 Skill。生成的 `skills/sample/SKILL.md` 会列出 `submit_counter` 和已授权的管理任务。

```sh
flowllm health_check
flowllm build_skill language=zh --output skills/sample/SKILL.md
```

示例应用名为 `sample`，因此指南里的命令以 `sample` 开头。仓库没有安装同名命令。使用本例时，将远程调用的命令名换成 `flowllm`，任务名和参数保持不变。

```sh
REQUEST_KEY="count-$(python -c 'import uuid; print(uuid.uuid4().hex)')"
TASK_ID=$(flowllm submit_counter request_key="$REQUEST_KEY" \
  | python -c 'import json, sys; print(json.load(sys.stdin)["answer"]["task_id"])')
flowllm manage_task action=get task_id="$TASK_ID"
```

如果处理结果后需要业务确认，在 Task 类上设置 `reconcile = True`。任务进入终态后，应用先把处理结果持久化，再由负责确认的 Step 调用 `await ctx.tasks.acknowledge(task_id)`。普通调用者只能确认自己的任务。确认只解除清理保护，未确认的记录会保留。

确认结果的 Job 需声明 `effect: manage` 并有权查询该任务。任务客户端还支持在调用者的管理权限内使用 `get`、`stop` 和 `retry`。

## 4. 处理重复提交和运行中断

![任务从排队、启动进入运行，最终可能成功、失败或取消。排队时可直接取消，运行中先进入停止流程。重试符合条件的失败任务会得到新任务 ID。](../../figure/task-lifecycle.svg)

| 情形 | 做法 |
| --- | --- |
| 提交后连接断开 | 同一调用者用相同键、类型和参数重发，检查 `reused`。同键不同内容会冲突 |
| 需要停止 | 执行 `flowllm manage_task action=stop task_id="$TASK_ID"`，再查询最终状态 |
| 任务失败 | 仅 `failed` 且类型允许重试、运行快照匹配时可 `retry`。新键产生新 ID，`retry_of` 指向旧任务 |
| Worker 重启 | 用原 ID 查询。可对比 PID 与进度，参见[真实进程测试](../../../tests/integration/test_restart.py) |
| Daemon 异常退出或机器重启 | 可能出现 `unknown` 或 `lost`，先核实业务结果，再决定是否重新提交 |
| 清理历史 | 用 `flowllm manage_task action=cleanup retention_days=7` 预览候选项，默认 `dry_run=true`。运行中或等待业务确认的记录受保护 |

示例结束后，在同一工作区运行 `flowllm daemon stop workspace.root=.sample workspace.instance=sample-demo`。停止 Daemon 会等待在跑的任务退出。

[管理动作参数](../reference/03-builtin-jobs.md) · [进程关系](../operations/01-deployment.md) · [文档首页](../index.md)
