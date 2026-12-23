# 部署与服务管理

[English](../../en/operations/01-deployment.md)

`flowdemo start` 启动示例应用。`flowllm start` 启动框架内置应用。每个工作区有一个 Daemon，负责管理服务 Worker 和独立任务。切换应用前先释放 8080 端口。

![Daemon 通过 ServiceManager 更换 Worker。TaskManager 管理的任务继续运行，任务 ID 和进程 PID 保持不变。](../../figure/runtime.svg)

## 选择服务命令

下表使用默认端口。每次选择一行，在终端 A 启动，在终端 B 调用。SDK 进程内用法见[四种接入方式](../reference/01-api.md)。

| 终端 A | 终端 B | 默认工作区 | MCP 工具 |
| --- | --- | --- | --- |
| `flowdemo start` | `flowdemo greet name=Flow` | `.flowdemo/` | `greet`, `languages` |
| `flowllm start` | `flowllm version` | `.flowllm/` | `version`, `health_check`, `help`, `build_skill` |

## 启动参数和客户端地址

| 启动参数 | 默认值 | 作用 |
| --- | --- | --- |
| `service.host` | `127.0.0.1` | 监听地址。跨机器访问需配置鉴权 |
| `service.port` | `8080` | CLI、HTTP 和 MCP 共用的端口，可选 1 到 65535 |
| `workspace.root` | `.flowdemo/` | 相对启动目录解析，保存服务状态 |
| `--config` | 可省略 | 加载 YAML，例如 `--config app.yaml`。同名命令行参数优先 |
| `service.mcp.enabled` | `true` | 设为 `false` 可停用 MCP，保留 CLI 和 HTTP |
| `service.mcp.path` | `/mcp` | MCP 客户端连接路径 |
| `service.mcp.prefix` | 空 | 只给 MCP 工具名加前缀，CLI 和 HTTP 仍用原名 |
| `service.token_env` | `FLOWLLM_TOKEN` | 保存管理员 token 的环境变量名，CLI 也从该变量取值 |

例如，先停止之前的服务，再在终端 A 改用 8090 端口。

```sh
# 可选：下例只修改端口，地址和工作区使用默认值
flowdemo start service.host=127.0.0.1 service.port=8090 workspace.root=.flowdemo
```

终端 B 把 `FLOWLLM_URL` 设为服务根地址，不带 `/mcp` 或任务名。该变量只改变客户端连接地址。

```sh
export FLOWLLM_URL=http://127.0.0.1:8090
flowdemo health_check
flowdemo greet name=Flow
```

MCP 地址相应变为 `http://127.0.0.1:8090/mcp`，HTTP 调用地址为 `http://127.0.0.1:8090/jobs/greet`。切回默认示例前，在启动目录执行 `flowdemo daemon stop`，在客户端执行 `unset FLOWLLM_URL`。

## 什么时候需要 token

默认只监听本机 `http://127.0.0.1:8080`，未配置鉴权时无需 token。服务端设置 `FLOWLLM_TOKEN` 或配置角色令牌后，所有远程请求都要带有效 token，包括健康检查。CLI 从环境变量读取，HTTP 和 MCP 使用 Bearer 认证。监听非回环地址必须配置鉴权。

本机试用时，用 `openssl rand -hex 32` 生成一次随机值，分别在两个终端设置同一值。请替换下面的占位符。也可在可信的启动目录放置 `.env`，详见[环境变量优先级](../reference/02-configuration.md)。不要把令牌写进 YAML、Skill 或版本库。

**终端 A 启动服务**

```sh
# 可选：本机启用鉴权时设置。跨机器访问必须启用鉴权。
export FLOWLLM_TOKEN="<same-private-token>"
flowdemo start service.host=127.0.0.1 service.port=8080
```

**终端 B 验证 CLI 和 HTTP**

```sh
export FLOWLLM_TOKEN="<same-private-token>"
flowdemo greet name=Flow
curl -H "Authorization: Bearer $FLOWLLM_TOKEN" --json '{"name":"Flow"}' http://127.0.0.1:8080/jobs/greet
```

MCP 客户端选择 Streamable HTTP，连接 `http://127.0.0.1:8080/mcp`，把同一令牌填入 Bearer Token。缺少令牌或令牌错误会返回 HTTP 401。权限受限的用户只能看到获准的工具。SDK 在进程内执行，不经过服务鉴权。

跨机器部署时可在配置令牌后运行 `flowdemo start service.host=0.0.0.0 service.port=8080`。`0.0.0.0` 是监听地址。客户端使用能访问的主机名或 IP，建议通过 HTTPS 反向代理连接。修改 `.env` 里的令牌后，在启动目录执行 `flowdemo daemon restart request_key=rotate-1`。每次新操作换一个请求键。若之前用 export 设置过同名变量，需要清除它并重新启动整个服务。要恢复本机免鉴权模式，先停止服务，再清除文件、终端和角色配置里的令牌。

## 管理框架内置服务

### 1. 选择工作区和端口

接着上例操作时，先在启动目录执行 `flowdemo daemon stop` 释放端口。下面的 curl 示例假设本机免鉴权。若保留鉴权，给 curl 加上 `-H "Authorization: Bearer $FLOWLLM_TOKEN"`。

```sh
flowllm start workspace.root=.flowllm service.host=127.0.0.1 service.port=8080
```

在终端 B 运行 `flowllm health_check` 和 `flowllm version`，也可以用 `curl --json '{}' http://127.0.0.1:8080/jobs/version`。HTTP、SSE 和 MCP 共用一个端口。

| 位置 | 保存内容 |
| --- | --- |
| `<工作区>/daemon/<instance>/state.db` | 任务、去重记录、调度暂停与维护状态等 |
| `<工作区>/daemon/<instance>/endpoint.json` | 本地管理连接信息，限制访问并避免分享 |
| `<工作区>/logs/<实例>/app.log` | Daemon 与 Worker 日志 |
| 同一日志目录的 `tasks/<task_id>.log` | 单个任务的输出 |

共享工作区的实例使用各自的 `workspace.instance`，同一机器上的端口也要分开。相对路径从启动目录解析。在另一个终端从同一目录运行 `flowllm daemon status`。切换到下面的运维示例前先运行 `flowllm daemon stop`。

### 2. 开启需要的管理工具

管理工具默认不公开。为服务端和管理终端设置相同的 `FLOWLLM_TOKEN`。本地试用可用 `openssl rand -hex 32` 生成临时值。令牌不要写入配置文件或提交到 Git。

```sh
flowllm start 'presets=["operations"]' \
  jobs.manage_service.exposure=http \
  jobs.machine_status.exposure=http \
  jobs.manage_jobs.exposure=http
```

**管理终端**

```sh
flowllm health_check
flowllm manage_service action=status
flowllm machine_status 'sections=["cpu","memory","gpu"]'
flowllm manage_jobs action=list
```

提供给其他主机时，配置认证并使用受保护的传输通道。未配置令牌时框架只允许本地回环地址，并拒绝匿名管理操作。不要把管理员令牌交给只需查询状态的 Agent。

### 3. 给只读用户分配权限

将只读配置保存为 `reader.yaml`。在服务进程中设置 `READER_TOKEN`，如保留管理员令牌，两者值须不同。停止前一个示例后运行 `flowllm start --config reader.yaml`。

```yaml
presets: [operations]
jobs:
  machine_status:
    exposure: tool
  manage_jobs:
    exposure: tool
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

### 4. 维护与重启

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

Worker 重启期间 HTTP 连接可能短暂中断，本地 `daemon status` 仍可查询状态。服务重新连通后，再运行 `flowllm health_check`。恢复后确认 `ready=true` 且 `worker_id` 已变化，也可以给 `status` 传入上一步返回的 `restart_id`。Worker 重启沿用启动参数，并重新读取 `.env` 和显式覆盖文件。文件格式错误、缺少显式文件、角色令牌无效或意外关闭鉴权时，守护进程会在停止旧 Worker 前拒绝重启。运行中的独立 Task 保留原环境，新 Task 使用更新后的环境，服务令牌仍会被过滤。更改 YAML、启动参数或启动终端导出的变量需停止并重新启动整个服务。

### 5. HTTP 不可用时

在服务启动目录执行。

| 目的 | 命令 |
| --- | --- |
| 查看状态 | `flowllm daemon status` |
| 替换 Worker | `flowllm daemon restart request_key="recover-$(python -c 'import uuid; print(uuid.uuid4().hex)')"` |
| 停止整个服务 | `flowllm daemon stop` |

若使用自定义工作区，附上相同的 `workspace.root=...` 或 `--config ...`。停止前确认长任务的处理方式，正常退出会等待活跃任务结束。

[故障排查](02-observability.md) · [管理参数表](../reference/03-builtin-jobs.md) · [文档首页](../index.md)
