# 部署与服务管理

[English](../../en/operations/01-deployment.md)

`flowdemo start` 启动示例应用。下文用 `flowllm start` 启动框架内置应用。每个工作区有一个 Daemon，负责管理服务 Worker 和独立任务。切换应用前先释放 8080 端口。

![Daemon 通过 ServiceManager 更换 Worker。TaskManager 管理的任务继续运行，任务 ID 和进程 PID 保持不变。](../../figure/runtime.svg)

## 1. 选择工作区和端口

```sh
flowllm start workspace_dir=.flowllm service.host=127.0.0.1 service.port=8080
```

HTTP、SSE 和 MCP 共用一个端口，默认只监听本机。

| 位置 | 保存内容 |
| --- | --- |
| `<工作区>/daemon/state.db` | 任务、去重记录、调度暂停与维护状态等 |
| `<工作区>/daemon/endpoint.json` | 本地管理连接信息，限制访问并避免分享 |
| `<启动目录>/logs/<应用名>-<工作区摘要>/app.log` | Daemon 与 Worker 日志 |
| 同一日志目录的 `tasks/<task_id>.log` | 单个任务的输出 |

每个实例使用自己的私有工作区和端口。相对路径从启动目录解析。在另一个终端从同一目录运行 `flowllm daemon status`。切换到下面的运维示例前先运行 `flowllm daemon stop`。

## 2. 开启需要的管理工具

管理工具默认不公开。为服务端和管理终端设置相同的 `FLOWLLM_TOKEN`。本地试用可用 `openssl rand -hex 32` 生成临时值。令牌不要写入配置文件或提交到 Git。

```sh
flowllm start 'presets=["operations"]' \
  jobs.manage_service.enable_serve=true \
  jobs.machine_status.enable_serve=true \
  jobs.manage_jobs.enable_serve=true
```

**管理终端**

```sh
flowllm health_check
flowllm manage_service action=status
flowllm machine_status 'sections=["cpu","memory","gpu"]'
flowllm manage_jobs action=list
```

提供给其他主机时，配置认证并使用受保护的传输通道。未配置令牌时框架只允许本地回环地址，并拒绝匿名管理操作。不要把管理员令牌交给只需查询状态的 Agent。

## 3. 给只读用户分配权限

将只读配置保存为 `reader.yaml`。在服务进程中设置 `READER_TOKEN`，如保留管理员令牌，两者值须不同。停止前一个示例后运行 `flowllm start config=reader.yaml`。

```yaml
presets: [operations]
jobs:
  machine_status:
    enable_serve: true
  manage_jobs:
    enable_serve: true
access:
  tokens:
    READER_TOKEN: reader
  roles:
    reader:
      jobs:
        help: {}
        health_check: {}
        machine_status: {sections: [memory]}
        manage_jobs: {actions: [get, list], targets: [health_check]}
```

读者在自己的客户端把获得的读者令牌设置为 `FLOWLLM_TOKEN`。此时 `flowllm machine_status` 只返回内存，显式请求 CPU 会被拒绝。普通角色不能获授 `manage_service`。HTTP 请求与 MCP 工具发现使用同一套身份配置。

## 4. 维护与重启

如果试过 `reader.yaml`，先执行 `flowllm daemon stop`，再用第 2 节的命令启动服务，并在客户端终端换回管理员令牌。在服务启动目录用同一个管理终端执行以下命令。重试同一操作时保留原请求键。

```sh
WORKER_ID=$(flowllm health_check | python -c 'import json, sys; print(json.load(sys.stdin)["answer"]["worker_id"])')
RUN_ID=$(python -c 'import uuid; print(uuid.uuid4().hex)')
flowllm manage_service action=drain expected_worker_id="$WORKER_ID" request_key="drain-$RUN_ID"
flowllm health_check
```

等待状态同步。排空后 `alive` 仍可为真，`ready` 会变为假。新业务请求返回 HTTP 503（`draining`）。此时仍可调用 `health_check`、`version`、`help` 和已获授权的管理工具。已有独立 Task 可继续运行。维护状态会跨 Worker 重启保留。

```sh
flowllm manage_service action=resume expected_worker_id="$WORKER_ID" request_key="resume-$RUN_ID"
flowllm manage_service action=restart expected_worker_id="$WORKER_ID" request_key="restart-$RUN_ID"
flowllm daemon status
```

Worker 重启期间 HTTP 连接可能短暂中断，本地 `daemon status` 仍可查询状态。服务重新连通后，再运行 `flowllm health_check`。恢复后确认 `ready=true` 且 `worker_id` 已变化，也可以给 `status` 传入上一步返回的 `restart_id`。Worker 重启使用 Daemon 保留的启动配置。修改了外部配置文件或进程环境时，应停止并重新启动整个服务。

## 5. HTTP 不可用时

在服务启动目录执行。

| 目的 | 命令 |
| --- | --- |
| 查看状态 | `flowllm daemon status` |
| 替换 Worker | `flowllm daemon restart request_key="recover-$(python -c 'import uuid; print(uuid.uuid4().hex)')"` |
| 停止整个服务 | `flowllm daemon stop` |

若使用自定义工作区，附上相同的 `workspace_dir=...` 或 `config=...`。停止前确认长任务的处理方式，正常退出会等待活跃任务结束。

[故障排查](02-observability.md) · [管理参数表](../reference/03-builtin-jobs.md) · [文档首页](../index.md)
