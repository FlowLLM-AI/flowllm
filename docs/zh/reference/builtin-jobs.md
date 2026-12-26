# 内置 Job 与参数

[English](../../en/reference/builtin-jobs.md)

在终端 A 启动框架内置应用，默认监听 `http://127.0.0.1:8080`。如果正在使用 FlowDemo，可先执行 `flowdemo daemon stop`，或使用[其他端口](../guide/deployment.md)。

```sh
# HTTP  http://127.0.0.1:8080
# MCP   http://127.0.0.1:8080/mcp
# 可选：本机默认免鉴权。启用鉴权时取消下一行注释并替换令牌
# export FLOWLLM_TOKEN="<your-private-token>"

# 地址和端口均可选。使用默认值时可简写为 flowllm start
flowllm start service.host=127.0.0.1 service.port=8080
```

在终端 B 检查服务。默认本机无需令牌，配置鉴权后需要有效的 `FLOWLLM_TOKEN`。

```sh
# 可选：改了地址或端口时，填服务根地址
# export FLOWLLM_URL="http://127.0.0.1:8080"
# 仅在服务启用鉴权时必填，使用服务端认可的令牌
# export FLOWLLM_TOKEN="<your-private-token>"

flowllm health_check
flowllm help
flowllm build_skill language=zh --output skills/flowllm/SKILL.md
```

## 用四种方式查询版本

以下示例都返回框架版本。CLI、HTTP 和 MCP 连接终端 A 的服务，SDK 返回当前 Python 环境中安装的版本。

### CLI

```sh
flowllm version
```

### HTTP

启用鉴权时，给 `curl` 加上 `-H "Authorization: Bearer $FLOWLLM_TOKEN"`。

```sh
curl --json '{}' \
  "${FLOWLLM_URL:-http://127.0.0.1:8080}/jobs/version"
```

### MCP

用 Streamable HTTP 连接服务的 `/mcp` 端点，调用 `version`，参数为 `{}`。

```python
import asyncio
import os
from fastmcp import Client

async def main():
    url = os.getenv("FLOWLLM_URL") or "http://127.0.0.1:8080"
    token = os.getenv("FLOWLLM_TOKEN") or None
    async with Client(url.rstrip("/") + "/mcp", auth=token) as client:
        result = await client.call_tool("version", {})
        print(result.structured_content["answer"])

asyncio.run(main())
```

### Python SDK

直接在当前进程查询，无需启动服务或提供 token。

```python
import asyncio
from flowllm import Application

async def main():
    async with Application() as app:
        result = await app.call("version")
        print(result.answer)

asyncio.run(main())
```

切换应用前，在启动目录执行 `flowllm daemon stop`。调用其他应用时，使用对应的命令和应用类，见 [FlowDemo 接口示例](interfaces.md)。

## 内置 Job 一览

10 个内置 Job 都使用 `json` 后端，由[预设](configuration.md)决定加载范围。用 `flowllm help` 查看当前身份可用的 HTTP 工具，用 `flowllm help name=manage_jobs` 查看已开放工具的参数。

| Job | Step | 来源 | 默认远程可用 | 用途 |
| --- | --- | --- | --- | --- |
| `version` | [VersionStep](../../../flowllm/steps/system/version.py) | 默认 | 是 | 查看应用版本 |
| `help` | [HelpStep](../../../flowllm/steps/system/help.py) | 默认 | 是 | 发现工具和输入参数 |
| `health_check` | [HealthCheckStep](../../../flowllm/steps/system/health_check.py) | 默认 | 是 | 检查 Worker 就绪状态 |
| `build_skill` | [BuildSkillStep](../../../flowllm/steps/system/build_skill.py) | 默认 | 是 | 生成 Agent 使用说明 |
| `machine_status` | [MachineStatusStep](../../../flowllm/steps/management/machine_status.py) | operations | 否 | 查询主机资源 |
| `manage_jobs` | [ManageJobsStep](../../../flowllm/steps/management/manage_jobs.py) | operations | 否 | 管理执行和调度 |
| `manage_components` | [ManageComponentsStep](../../../flowllm/steps/management/manage_components.py) | operations | 否 | 查看组件与依赖 |
| `manage_plugins` | [ManagePluginsStep](../../../flowllm/steps/management/manage_plugins.py) | operations | 否 | 查看已启用插件 |
| `manage_service` | [ManageServiceStep](../../../flowllm/steps/management/manage_service.py) | 受管 | 否 | 管理 Worker，仅限管理员 |
| `manage_task` | [ManageTaskStep](../../../flowllm/steps/management/manage_task.py) | 受管 | 否 | 管理独立任务 |

## 基础查询、Skill 与机器状态

| Job | 参数 | 例子 | 读哪里 |
| --- | --- | --- | --- |
| `version` | 无 | `flowllm version` | `answer` 为应用版本，`metadata.framework_version` 为框架版本 |
| `help` | `name` 可选 | `flowllm help name=version` | `answer` 数组中的 `name`、`description` 和 `parameters` |
| `health_check` | 无 | `flowllm health_check` | `answer.ready`、`alive` 和 `worker_id` |
| `build_skill` | `language` 可选，`en` 或 `zh` | `flowllm build_skill language=zh` | `answer` 返回 Markdown，可用 `--output SKILL.md` 保存 |
| `machine_status` | `sections` 可选，非空且无重复的字符串数组 | `flowllm machine_status 'sections=["memory"]'` | `answer.sections.memory` 下的 `status`、`data`、`reason` 和 `sampled_at` |

`machine_status` 可选 `system`、`cpu`、`memory`、`swap`、`gpu`、`disk`、`network`，省略时查询权限内全部分区。`--output` 是[通用 CLI 选项](interfaces.md)，不属于 Job 参数。

## 管理动作的共同约定

先[启用管理工具并配置令牌](../guide/deployment.md)。32 个动作都必传 `action`。未注明默认值的可选字段默认为 `null`。

- 支持 `cursor` 的动作可分页查询，使用 `limit`（1～1000）和字符串 `cursor`，从 `answer.items` 读取结果。把 `next_cursor` 传给下一次查询，直到它为 `null`。
- `expected_worker_id` 取自刚查询的 `health_check`。Worker 已更换时先核对状态，再决定是否重发。
- `request_key` 由调用方提供。同一意图的重发使用原键，新操作使用新键。服务、任务、后台 Job 的去重记录分别管理。

如果第一页返回 `next_cursor="2"`，可以直接传 `cursor=2`。`manage_task action=list` 返回 `task-` 开头的游标，翻页时原样传回，保持筛选条件不变。新提交的任务会在刷新第一页时出现。

```sh
flowllm manage_jobs action=list limit=2
flowllm manage_jobs action=list limit=2 cursor=2
```

## manage_jobs

用 `flowllm manage_jobs action=history name=version limit=5` 查询当前 Worker 上最近 5 次 `version` 执行记录。

| `action` | 其他必填参数 | 可选参数及默认值 | 返回内容或行为 |
| --- | --- | --- | --- |
| `list` | — | `cursor`、`limit=50`、`mode`、`state` | 按返回模式或状态筛选 Job |
| `get` | `name` | — | 步骤、调度和最后一次执行 |
| `running` | — | `name`、`cursor`、`limit=50` | 正在执行的记录 |
| `history` | `name` | `cursor`、`limit=50`、`state`、`execution_id` | 指定 Job 的近期执行 |
| `stats` | — | `name` | 执行次数、失败数、平均耗时 |
| `pause` | `name`、`expected_worker_id` | — | 暂停 Cron 后续调度 |
| `resume` | `name`、`expected_worker_id` | — | 恢复 Cron |
| `cancel` | `name`、`expected_worker_id`、`execution_id` | — | 请求取消一次执行，返回 `cancelling` |
| `restart` | `name`、`expected_worker_id`、`request_key` | — | 重启该 Job 的定时器 |

## manage_components

目标由组件类型 `kind` 和实例名 `name` 唯一标识。选择运维预设，设置 `jobs.manage_components.expose=true` 并配置管理员令牌后，可运行 `flowllm manage_components action=health kind=machine name=default`。

| `action` | 其他必填参数 | 可选参数及默认值 | 返回内容或行为 |
| --- | --- | --- | --- |
| `list` | — | `kind` | 组件类型、实例名、后端和启动状态 |
| `get` | `kind`、`name` | — | 组件信息和可见的依赖项 |
| `health` | `kind`、`name` | — | 组件自检结果 |
| `stats` | `kind`、`name` | — | 组件指标，未实现时为 `unsupported` |

## manage_plugins

选择运维预设，设置 `jobs.manage_plugins.expose=true` 并配置管理员令牌后，用 `flowllm manage_plugins action=list` 查看服务已加载的插件。`flowllm plugins list` 查看本地环境中可发现的插件。

| `action` | 其他必填参数 | 可选参数及默认值 | 返回内容或行为 |
| --- | --- | --- | --- |
| `list` | — | — | 当前应用启用的可见插件 |
| `get` | `name` | — | 版本、后端、可见 Job 和 API 版本 |

## manage_service

`flowllm manage_service action=status` 返回服务状态、Worker 身份、任务摘要和资源统计。设置 `jobs.manage_service.expose=true` 后，使用管理员令牌的 Agent 也可通过 MCP 调用 `manage_service`，传入 `{"action":"status"}`。本地恢复命令 `flowllm daemon status` 使用工作区通道。

HTTP 和 MCP 都先发出重启回执，再通知守护进程切换 Worker。回执中的 `worker_id` 是目标实例的编号，需等到该实例就绪才能确认重启成功。

| `action` | 其他必填参数 | 可选参数及默认值 | 返回内容或行为 |
| --- | --- | --- | --- |
| `status` | — | `restart_id` | 当前状态，可跟踪一次重启 |
| `restart` | `request_key` | `expected_worker_id` | 受理重启，返回 `restart_id` 和目标 Worker ID |
| `diagnose` | — | — | 状态、心跳距今秒数和近期事件 |
| `logs` | — | `cursor`、`limit=50`、`source=worker` | 应用日志，`source` 可选 `daemon` 或 `worker` |
| `history` | — | `cursor`、`limit=50` | 服务生命周期记录 |
| `drain` | `request_key`、`expected_worker_id` | — | 进入维护状态，暂停接收新业务请求 |
| `resume` | `request_key`、`expected_worker_id` | — | 退出维护状态 |

## manage_task

`flowllm manage_task action=types` 返回允许查看的任务类型。未注册类型时得到空列表。普通角色只能查看自己提交且类型获准的任务，管理员可以查看所有人的任务。可运行的 `counter` 示例见[独立任务](../concepts/tasks.md)。

| `action` | 其他必填参数 | 可选参数及默认值 | 返回内容或行为 |
| --- | --- | --- | --- |
| `types` | — | `name` | 参数模型及是否允许直接提交、重试 |
| `submit` | `name`、`request_key`、`args` | — | `args` 为对象，返回 `task_id`、`state` 和 `reused` |
| `list` | — | `name`、`cursor`、`limit=50`、`state` | 按类型、状态查看可见任务 |
| `get` | `task_id` | — | 进度、结果、资源、错误及来源 |
| `logs` | `task_id` | `cursor`、`limit=50` | 任务日志和截断标记 |
| `stop` | `task_id` | `grace_seconds=10` | 请求停止，宽限期为 0～60 秒 |
| `retry` | `task_id`、`request_key` | — | 为可重试的失败任务创建新任务 |
| `delete` | `task_id` | — | 删除可清理的终态记录与日志 |
| `cleanup` | `retention_days` | `name`、`limit=100`、`dry_run=true` | 按正整数天数筛选，默认仅预览 |
| `stats` | — | `name` | 按状态统计任务数 |

参数定义见 [Job、组件和插件](../../../flowllm/schema/management.py)、[服务](../../../flowllm/schema/daemon.py)、[独立任务](../../../flowllm/schema/task.py)。[返回文档首页](../index.md)
