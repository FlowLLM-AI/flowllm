# 部署与服务管理

[English](../../en/operations/01-deployment.md)

在一台 Linux 或 macOS 主机上，一个受管工作区对应一个 Daemon。它分别管理提供服务的 Worker 和执行独立任务的进程。

![Daemon 通过 ServiceManager 更换 Worker。TaskManager 管理的任务继续运行，任务 ID 和进程 PID 保持不变。](../../figure/runtime.svg)

## 1. 选择工作区和端口

```sh
flowllm start workspace_dir=.flowllm service.host=127.0.0.1 service.port=8080
```

默认监听本机。一个 Worker 在同一端口提供普通 HTTP、SSE 和 MCP。进程内嵌入不需要这个启动命令。

| 位置 | 保存内容 |
| --- | --- |
| `<工作区>/daemon/state.db` | 任务、去重记录、调度暂停与维护状态等 |
| `<工作区>/daemon/endpoint.json` | 本地管理连接信息，限制访问并避免分享 |
| `<启动目录>/logs/<应用名>-<工作区摘要>/app.log` | Daemon 与 Worker 日志 |
| 同一日志目录的 `tasks/<task_id>.log` | 单个任务的输出 |

每个实例使用自己的私有工作区和端口。相对路径从启动目录解析。在另一个终端从同一目录运行 `flowllm daemon status`。切换到下面的运维示例前先运行 `flowllm daemon stop`。

## 2. 开启需要的管理工具

管理 Job 默认不公开。先通过环境或密钥管理工具为服务端和管理终端设置相同的私密 `FLOWLLM_TOKEN`，不要把真实值写进配置或提交到仓库。本地试用时，可用 `openssl rand -hex 32` 生成临时令牌，在两个终端将 `FLOWLLM_TOKEN` 设为这个值。以下命令增加三个远程管理工具。

```sh
flowllm start 'presets=["operations"]' \
  jobs.manage_service.enable_serve=true \
  jobs.machine_status.enable_serve=true \
  jobs.manage_jobs.enable_serve=true
```

在管理终端检查配置。

```sh
flowllm health_check
flowllm manage_service action=status
flowllm machine_status 'sections=["cpu","memory","gpu"]'
flowllm manage_jobs action=list
```

提供给其他主机时，配置认证并使用受保护的传输通道。未配置令牌时框架只允许本地回环地址，并拒绝匿名管理操作。不要把管理员令牌交给只需查询状态的 Agent。

## 3. 给只读用户分配权限

以下为另一套配置，保存为 `reader.yaml`。在服务进程中设置 `READER_TOKEN`，如保留管理员令牌，两者值须不同。停止前一个示例后运行 `flowllm start config=reader.yaml`。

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

如果试过 `reader.yaml`，先执行 `flowllm daemon stop`，再用第 2 节的命令启动服务，并在客户端终端换回管理员令牌。先运行 `flowllm health_check`，把 `answer.worker_id` 复制到变量中。每次新的维护操作使用新请求键。

```sh
WORKER_ID='replace-with-current-worker-id'
flowllm manage_service action=drain expected_worker_id="$WORKER_ID" request_key=maintain-1
flowllm health_check
flowllm manage_service action=resume expected_worker_id="$WORKER_ID" request_key=resume-1
```

等待状态同步。排空后 `alive` 仍可为真，`ready` 会变为假。新业务请求返回 HTTP 503（`draining`）。此时仍可调用 `health_check`、`version`、`help` 和已获授权的管理工具。已有独立 Task 可继续运行。维护状态会跨 Worker 重启保留。

```sh
flowllm manage_service action=restart expected_worker_id="$WORKER_ID" request_key=deploy-1
flowllm manage_service action=status
```

重启期间 HTTP 连接可能短暂中断。服务重新连通后，再运行 `flowllm health_check`。恢复后确认 `ready=true` 且 `worker_id` 已变化，也可以给 `status` 传入上一步返回的 `restart_id`。Worker 重启使用 Daemon 保留的启动配置。修改了外部配置文件或进程环境时，应停止并重新启动整个服务。

## 5. HTTP 不可用时

从启动目录使用本地管理通道。以下是三个独立操作，按需选择。

| 目的 | 命令 |
| --- | --- |
| 查看状态 | `flowllm daemon status` |
| 替换 Worker | `flowllm daemon restart request_key=recover-1` |
| 停止整个服务 | `flowllm daemon stop` |

若使用自定义工作区，附上相同的 `workspace_dir=...` 或 `config=...`。停止前确认长任务的处理方式，正常退出会等待活跃任务结束。

[故障排查](02-observability.md) · [管理参数表](../reference/03-builtin-jobs.md) · [文档首页](../index.md)
