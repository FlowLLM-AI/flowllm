# 内置 Job 与参数

[English](../../en/reference/builtin-jobs.md)

内置应用和 FlowDemo 默认使用同一端口。若 FlowDemo 正在运行，先在它的启动目录执行 `flowdemo daemon stop`，或[选择其他端口](../guide/deployment.md)。

在终端 A 运行 `flowllm start`，在终端 B 查询服务。

```sh
flowllm health_check
flowllm help
flowllm help name=version
flowllm version --json
```

CLI、HTTP 和 MCP 返回服务端版本，进程内 SDK 返回本机安装的版本。[接口参考](interfaces.md)说明了各入口的请求格式和返回值。验证结束后在启动目录执行 `flowllm daemon stop`。

## 内置 Job 一览

`flowllm run` 和普通 Python 嵌入从框架的 `default.yaml` 加载 7 个内置 Job，详见[生成的默认配置](../../defaults.yaml)。`flowllm start` 自动叠加 `managed.yaml`，通过守护进程提供的 `daemon_client` 增加 `manage_service` 和 `manage_task`，共 9 个。应用配置和插件选择不影响这两份框架配置的加载条件。

默认只开放 `version`、`help` 和 `health_check`。开放管理 Job 前请阅读[部署指南](../guide/deployment.md)。

| Job | Step | 默认远程可用 | 用途 |
| --- | --- | --- | --- |
| `version` | [VersionStep](https://github.com/agentscope-ai/ReMe/blob/0cdb0912adcef9519071248aad7da5f4c3bf312f/app/steps/system/version.py) | 是 | 查看应用版本 |
| `help` | [HelpStep](https://github.com/agentscope-ai/ReMe/blob/0cdb0912adcef9519071248aad7da5f4c3bf312f/app/steps/system/help.py) | 是 | 发现工具和输入参数 |
| `health_check` | [HealthCheckStep](https://github.com/agentscope-ai/ReMe/blob/0cdb0912adcef9519071248aad7da5f4c3bf312f/app/steps/system/health_check.py) | 是 | 检查 Worker 就绪状态 |
| `machine_status` | [MachineStatusStep](https://github.com/agentscope-ai/ReMe/blob/0cdb0912adcef9519071248aad7da5f4c3bf312f/app/steps/management/machine_status.py) | 否 | 查询主机资源 |
| `manage_jobs` | [ManageJobsStep](https://github.com/agentscope-ai/ReMe/blob/0cdb0912adcef9519071248aad7da5f4c3bf312f/app/steps/management/manage_jobs.py) | 否 | 管理执行和调度 |
| `manage_components` | [ManageComponentsStep](https://github.com/agentscope-ai/ReMe/blob/0cdb0912adcef9519071248aad7da5f4c3bf312f/app/steps/management/manage_components.py) | 否 | 查看组件与依赖 |
| `manage_plugins` | [ManagePluginsStep](https://github.com/agentscope-ai/ReMe/blob/0cdb0912adcef9519071248aad7da5f4c3bf312f/app/steps/management/manage_plugins.py) | 否 | 查看已启用插件 |
| `manage_service` | [ManageServiceStep](https://github.com/agentscope-ai/ReMe/blob/0cdb0912adcef9519071248aad7da5f4c3bf312f/app/steps/management/manage_service.py) | 否 | 管理当前服务的 Worker |
| `manage_task` | [ManageTaskStep](https://github.com/agentscope-ai/ReMe/blob/0cdb0912adcef9519071248aad7da5f4c3bf312f/app/steps/management/manage_task.py) | 否 | 管理独立任务 |

## 基础查询和机器状态

| Job | 参数 | 例子 | 读哪里 |
| --- | --- | --- | --- |
| `version` | 无 | `flowllm version` | `answer` 为应用版本，`metadata.framework_version` 为框架版本 |
| `help` | 可选 `name` | `flowllm help name=version` | 无参时列出摘要，传参后返回完整名称 `name`、描述 `description` 和参数 `parameters` |
| `health_check` | 无 | `flowllm health_check` | `answer.ready`、`alive` 和 `worker_id` |
| `machine_status` | `sections` 可选，非空且无重复的字符串数组 | `flowllm machine_status 'sections=["memory"]'` | `answer.sections.memory` 下的 `status`、`data`、`reason` 和 `sampled_at` |

`machine_status` 支持 `system`、`cpu`、`memory`、`swap`、`gpu`、`disk` 和 `network`。省略 `sections` 以请求全部。CLI 加 `--json` 可获取含元数据的完整响应。

## 管理动作的共同约定

[仅开放需要的任务](../guide/deployment.md)。各操作有各自的参数，开放后可用 `flowllm help name=manage_jobs` 查看。

- 支持 `cursor` 的动作可分页查询，使用 `limit`（1～1000）和字符串 `cursor`，从 `answer.items` 读取结果。把 `next_cursor` 传给下一次查询，直到它为 `null`。
- `expected_worker_id` 取自刚查询的 `health_check`。Worker 已更换时先核对状态，再决定是否重发。
- 同一个 Job 的并发重启请求共用一次定时器重启。完成后再次请求会重新启动定时器。
- 同一时间表、同名任务和相同校验后参数会复用尚未结束的任务。

如果第一页返回 `next_cursor="2"`，可以直接传 `cursor=2`。`manage_task action=list` 返回 `task-` 开头的游标，翻页时原样传回，保持筛选条件不变。新提交的任务会在刷新第一页时出现。

```sh
flowllm manage_jobs action=list limit=2
flowllm manage_jobs action=list limit=2 cursor=2
```

## manage_jobs

用 `flowllm manage_jobs action=history name=version limit=5` 查询当前 Worker 上最近 5 次 `version` 执行记录。

| `action` | 其他必填参数 | 可选参数及默认值 | 返回内容或行为 |
| --- | --- | --- | --- |
| `list` | — | `cursor`、`limit=50`、`state` | 按状态筛选 Job |
| `get` | `name` | — | 步骤、调度和最后一次执行 |
| `running` | — | `name`、`cursor`、`limit=50` | 正在执行的记录 |
| `history` | `name` | `cursor`、`limit=50`、`state`、`execution_id` | 指定 Job 的近期执行 |
| `stats` | — | `name` | 执行次数、失败数、平均耗时 |
| `pause` | `name`、`expected_worker_id` | — | 暂停该 Job 的所有后续调度 |
| `resume` | `name`、`expected_worker_id` | — | 恢复该 Job 的调度 |
| `cancel` | `name`、`expected_worker_id`、`execution_id` | — | 请求取消一次执行，返回 `cancelling` |
| `restart` | `name`、`expected_worker_id` | — | 重启该 Job 的定时器 |

## manage_components

设置 `jobs.builtin.manage_components.expose=true` 和服务令牌，即可用 `flowllm manage_components action=health kind=machine name=default` 查询。用组件类型和实例名共同指定目标。

| `action` | 其他必填参数 | 可选参数及默认值 | 返回内容或行为 |
| --- | --- | --- | --- |
| `list` | — | `kind` | 组件类型、实例名、后端和启动状态 |
| `get` | `kind`、`name` | — | 组件信息和可见的依赖项 |
| `health` | `kind`、`name` | — | 组件自检结果 |
| `stats` | `kind`、`name` | — | 组件指标，未实现时为 `unsupported` |

## manage_plugins

公开 `builtin.manage_plugins` 后，用 `flowllm manage_plugins action=list` 查看此应用加载的插件。`flowllm plugin list` 无需启动应用即可检查本地安装。

| `action` | 其他必填参数 | 可选参数及默认值 | 返回内容或行为 |
| --- | --- | --- | --- |
| `list` | — | — | 当前应用启用的可见插件 |
| `get` | `name` | — | 发行包版本、后端、依赖和任务 |

## manage_service

仅为可信服务客户端公开 `builtin.manage_service`。`action=status` 返回工作进程、任务和资源摘要。HTTP 不可用时，可在本机执行 `flowllm daemon status`。

HTTP 和 MCP 都先发出重启回执，再通知守护进程切换 Worker。回执中的 `worker_id` 是目标实例的编号，需等到该实例就绪才能确认重启成功。

重复调用 `drain` 或 `resume` 会维持目标状态。同时发起的第二次重启会返回 `restart_in_progress`（HTTP 409）。请保留首次回执的 `restart_id`。完成后再次请求可以重新启动 Worker。用 `status` 和 `restart_id` 可查询当前重启进度，或最近 100 条服务事件中保留的重启结果。

| `action` | 其他必填参数 | 可选参数及默认值 | 返回内容或行为 |
| --- | --- | --- | --- |
| `status` | — | `restart_id` | 当前状态，可跟踪一次重启 |
| `get_launch` | — | — | 当前启动参数、声明的环境变量，敏感值脱敏 |
| `restart` | — | `expected_worker_id`、`env`、`cli_args` | 校验覆盖设置并请求替换工作进程 |
| `diagnose` | — | — | 状态、心跳距今秒数和近期事件 |
| `logs` | — | `cursor`、`limit=50`、`source=worker` | 应用日志，`source` 可选 `daemon` 或 `worker` |
| `history` | — | `cursor`、`limit=50` | 服务生命周期记录 |
| `drain` | `expected_worker_id` | — | 进入维护状态，暂停接收新业务请求 |
| `resume` | `expected_worker_id` | — | 退出维护状态 |

## manage_task

`flowllm manage_task action=types` 列出注册的任务类型。手动执行使用 `task NAME`，自动提交由定时 Step 完成。[Task 示例](../concepts/tasks.md)

| `action` | 其他必填参数 | 可选参数及默认值 | 返回内容或行为 |
| --- | --- | --- | --- |
| `types` | — | `name` | 输入参数和手动执行支持 |
| `list` | — | `name`、`cursor`、`limit=50`、`state` | 按类型、状态查看可见任务 |
| `get` | `task_id` | — | 进度、结果、资源、错误及来源 |
| `logs` | `task_id` | `cursor`、`limit=50` | 任务日志和截断标记 |
| `stop` | `task_id` | `grace_seconds=10` | 请求停止，宽限期为 0～60 秒 |
| `delete` | `task_id` | — | 删除可清理的终态记录与日志 |
| `cleanup` | `retention_days` | `name`、`limit=100`、`dry_run=true` | 按正整数天数筛选，默认仅预览 |
| `stats` | — | `name` | 按状态统计任务数 |

参数定义见 [Job、组件和插件](https://github.com/agentscope-ai/ReMe/blob/0cdb0912adcef9519071248aad7da5f4c3bf312f/app/schema/management.py)、[服务](https://github.com/agentscope-ai/ReMe/blob/0cdb0912adcef9519071248aad7da5f4c3bf312f/app/schema/daemon.py)、[独立任务](https://github.com/agentscope-ai/ReMe/blob/0cdb0912adcef9519071248aad7da5f4c3bf312f/app/schema/task.py)。[返回文档首页](../index.md)
