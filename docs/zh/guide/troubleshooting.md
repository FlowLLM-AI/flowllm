# 监控与问题排查

[English](../../en/guide/troubleshooting.md)

**安装 FlowLLM 后提示 `flowdemo: command not found`？** 发布包提供 `flowllm`。要用 `flowdemo` 或 News，需要安装[源码示例](../start/quickstart.md#从源码安装并体验-flowdemo)。如果找不到主机指标，先[检查 Machine 的可见性](machine.md)。

使用启动应用时的命令名。下文以 `flowllm` 为例。排查 FlowDemo 时，先运行 `flowdemo health_check` 和 `flowdemo help name=greet`。管理命令需要[开启管理功能并配置凭证](deployment.md)。

## 先做三项检查

本例假定终端 A 已执行 `flowllm start`。在终端 B 使用默认地址 `http://127.0.0.1:8080` 检查。若端口不同，先设置 `FLOWLLM_URL`。配置了鉴权时，健康检查也需要 `FLOWLLM_TOKEN`。

```sh
flowllm health_check
flowllm help
flowllm daemon status
```

`health_check` 和 `help` 通过 HTTP 调用。`daemon status` 读取本地工作区，需在服务所在主机的启动目录执行。使用自定义工作区时，附上启动时的 `workspace.root=...` 或 `config=app.yaml`。

| 症状 | 先看什么 | 下一步 |
| --- | --- | --- |
| 启动时报 `already_running` | 同一工作区是否已有 Daemon | 查询本地状态，或换独立工作区和端口 |
| 连接失败 | 地址、端口、`FLOWLLM_URL`、启动日志 | 确认服务进程在运行，检查客户端能否访问该地址 |
| `alive=true`、`ready=false` | `manage_service action=status` 中的 `drained` | 确认维护是否结束，再按当前 Worker ID 恢复 |
| HTTP 401 / 403 | 令牌错误或操作被拒绝 | 检查令牌设置和请求操作 |
| HTTP 404 或工具缺失 | 查看 `help` 和工具列表 | 检查插件选择、`enabled`、`expose` 和 MCP 前缀 |
| 定时任务未执行 | `manage_jobs action=get` 的 `schedules` | 核对时区、初始化、暂停状态和调度器 |
| Task 没有执行 | 查看 `last_run.task_ids` 和工作进程日志 | 检查时间表和守护进程连接 |
| Skill 示例失效 | 查看 `help name=greet` | 修改指南，重新加载 Agent |

Worker 就绪时，某个定时任务仍可能已停止。用 `manage_jobs action=get name=JOB` 查看 `answer.schedules` 中各定时器的 `state`、`error` 和 `next_run_at`。Worker 日志保留原级别，普通输出按 `INFO` 处理。日志页出现 `truncated=true` 表示部分旧内容或过长的行已被截断。

## 追踪一次调用

| 线索 | 何时使用 |
| --- | --- |
| `request_id` | 串联同一次请求中的嵌套调用 |
| `execution_id` | 定位某次 Job 执行，历史记录可带 `failed_step` |
| `worker_id` | 判断查询的是否为原 Worker。Job 历史在当前实例内保存 |
| `task_id` | 跨 Worker 查询独立任务的进度、结果和日志 |
| `restart_id` | 通过 `daemon status` 跟踪一次 Worker 重启 |

```sh
flowllm manage_service action=diagnose
flowllm manage_service action=logs source=worker limit=20
flowllm version --json
flowllm manage_jobs action=history name=version limit=5 --json
flowllm manage_jobs action=stats name=version
```

在 `version` 的 `metadata` 中复制 `execution_id`，然后在 `history` 的 `answer.items` 里查找同一个 ID。如果期间更换过 Worker，先比较两份响应的 `metadata.worker_id`。

如果业务 Step 提交了任务，从 `metadata.task_ids` 取 ID，开启任务管理后使用 `manage_task action=get` 查看 `origin` 和 `result`。任务输出在 `manage_task action=logs` 中单独查询。

## 理解资源指标

`machine_status` 读取整台主机的资源，`manage_service action=status` 汇总 Daemon、Worker 和任务进程的 CPU、RSS。单个任务的采样见 `manage_task action=get` 的 `resources`。

默认服务不公开 `machine_status`。如果前面的服务仍在运行，请在启动目录执行 `flowllm daemon stop`。在两个终端中设置相同的 `FLOWLLM_TOKEN`，然后在终端 A 启动本地服务并开放主机指标。

```sh
flowllm start jobs.machine_status.expose=true
```

在终端 B 进入同一启动目录，读取指标，检查结束后停止服务。

```sh
flowllm machine_status 'sections=["cpu","memory","gpu","disk","network"]'
flowllm daemon stop
```

先看 `sampled_at` 和各分区的 `status`、`reason`。首次采样时磁盘和网络速率可能为 `null`，请在五秒后再查。如果 `reason` 为 `counters_unavailable`，表示系统无法提供计数器。网络分区会报告 `unavailable`，磁盘分区仍可读取容量时会报告 `partial`。进程树 CPU 可超过 100%。GPU 数据取决于设备与采集工具，Apple 统一内存设备可能只有共享内存用量。缺失值不能当作 0。

## 在 Python 中订阅事件

```python
import asyncio
from flowllm import FlowLLMApp

async def report(event):
    print(event.type, event.origin["execution_id"])

async def main():
    async with FlowLLMApp(plugins=[]) as app:
        app.events.subscribe("job.succeeded", report)
        await app.call("version")

asyncio.run(main())
```

可订阅 `job.started`、`job.succeeded`、`job.failed`、`job.cancelled` 等事件。`subscribe` 返回取消订阅的函数。事件队列有容量限制，处理超时和队列满都可能造成漏报。要确认任务最终结果，回查任务记录。

[事件分发实现](https://github.com/agentscope-ai/ReMe/blob/main/app/src/core/events.py) · [错误码](../reference/interfaces.md)
