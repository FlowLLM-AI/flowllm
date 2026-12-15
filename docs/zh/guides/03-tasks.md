# 独立任务

[English](../../en/guides/03-tasks.md)

如果一次计算要持续很久，且需要在 Worker 重启期间继续执行，可以把它注册成 Task。Worker 接收请求，Daemon 管理队列，每个 Task 在独立的 Python 进程中运行。

## 1. 运行计数示例

仓库的 [Counter](../../../tests/integration/sample_app.py) 每隔 0.1 秒上报一次进度。以下命令在仓库根目录运行，使用已安装 FlowLLM 的环境和空闲的 8080 端口。按[部署指南](../operations/01-deployment.md)在两个终端配置相同的私有 `FLOWLLM_TOKEN`。管理工具中只开放任务管理。

终端 A 启动示例应用。`sample_app` 只存在于仓库测试目录中。

```sh
PYTHONPATH=tests/integration python -c 'from sample_app import Sample
from flowllm import run_cli
run_cli(Sample)' start jobs.manage_task.enable_serve=true
```

终端 B 通过远程 CLI 调用。`flowllm` 在这里是 HTTP 客户端。

```sh
flowllm manage_task action=types
flowllm manage_task action=submit name=counter 'args={"steps":300}' request_key=count-1
flowllm manage_task action=list name=counter
```

从提交结果的 `answer.task_id` 取出 ID，替换下方示例值。

```sh
TASK_ID='replace-with-returned-task-id'
flowllm manage_task action=get task_id="$TASK_ID"
flowllm manage_task action=logs task_id="$TASK_ID"
```

提交成功表示已受理。要启动另一个计数任务，请更换 `request_key`。用 `count-1` 和相同参数重复提交会返回原任务。`state=running` 时查看 `progress.step`，`state=succeeded` 后读取 `result.done`。进度和日志分开保存，`logs` 用于查看进程输出。

## 2. 开发自己的 Task

在可导入的应用模块里定义任务，并把注册函数交给 `AppSpec`。这里用短循环示范进度与协作取消。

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

默认 `direct=False`，只有明确允许直接提交的类型才可通过 `manage_task action=submit` 创建。任务进程可以用 `async with ctx.component(kind, name)` 打开自己的组件依赖。不要传入客户端连接或运行中的对象。

## 3. 通过业务 Step 提交

如果需要先校验业务条件，在受管应用的 Step 中使用框架提供的 `daemon_client`。注册下列 Step 后，在其配置里指定 `daemon_client: default`，并通过 `request_key` 标识同一次提交意图。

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

只有接入 Daemon 的实例才提供这个组件。由 Step 提交时，框架还会把任务 ID 加入本次 Job 的 `metadata.task_ids`，便于追踪。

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

示例结束后，在同一工作区运行 `flowllm daemon stop workspace_dir=.sample`。停止 Daemon 会等待在跑的任务退出。

[管理动作参数](../reference/03-builtin-jobs.md) · [进程关系](../operations/01-deployment.md) · [文档首页](../index.md)
