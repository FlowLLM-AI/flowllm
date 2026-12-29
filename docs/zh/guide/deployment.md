# 部署与服务管理

[English](../../en/guide/deployment.md)

部署 FlowLLM 可以使用[发布包](../start/quickstart.md)。以 `flowdemo` 开头的命令需要单独安装[源码示例](../start/quickstart.md#从源码安装并体验-flowdemo)。两个应用默认共用 8080 端口，切换前在原启动目录停止当前实例。

每个工作区实例有一个守护进程，负责管理提供服务的 Worker 和独立任务。

请在 Linux 或 macOS 上启动守护进程。Windows 客户端可以通过 `--url` 连接服务。

![Daemon 通过 ServiceManager 更换 Worker。TaskManager 管理的任务继续运行，任务 ID 和进程 PID 保持不变。](../../figure/runtime.svg)

## 选择服务命令

下表使用默认端口。每次选择一行，在终端 A 启动，在终端 B 调用。SDK 进程内用法见[四种接入方式](../reference/interfaces.md)。

| 终端 A | 终端 B | 默认工作区 | MCP 工具 |
| --- | --- | --- | --- |
| `flowllm start` | `flowllm version` | `.flowllm/` | `version`、`health_check`、`help` |
| `flowdemo start` | `flowdemo greet name=Flow` | `.flowdemo/` | `greet`, `languages`, `version`, `help`, `health_check` |

## 启动参数和客户端地址

| 启动参数 | 默认值 | 作用 |
| --- | --- | --- |
| `service.host` | `127.0.0.1` | 监听地址。跨机器访问需配置鉴权 |
| `service.port` | `8080` | CLI、HTTP 和 MCP 共用的端口，可选 1 到 65535 |
| `workspace.root` | `.flowdemo/` | 相对启动目录解析，保存服务状态 |
| `config` | `default` | 通过 `config=app.yaml` 选择文件 |
| `service.mcp.enabled` | `true` | 设为 `false` 可停用 MCP，保留 CLI 和 HTTP |
| `service.mcp.path` | `/mcp` | MCP 客户端连接路径 |
| `service.mcp.prefix` | 空 | 只给 MCP 工具名加前缀，CLI 和 HTTP 仍用原名 |
| `service.token_env` | `FLOWDEMO_TOKEN` | 服务端读取令牌的环境变量名 |

例如，先停止之前的服务，再在终端 A 改用 8090 端口。

```sh
# Optional overrides. This example changes only the port.
flowdemo start service.host=127.0.0.1 service.port=8090 workspace.root=.flowdemo
```

终端 B 把 `FLOWDEMO_URL` 设为服务根地址，不带 `/mcp` 或任务名。该变量只改变客户端连接地址。

```sh
export FLOWDEMO_URL=http://127.0.0.1:8090
flowdemo health_check
flowdemo greet name=Flow
```

MCP 地址相应变为 `http://127.0.0.1:8090/mcp`，HTTP 调用地址为 `http://127.0.0.1:8090/jobs/greet`。切回默认示例前，在启动目录执行 `flowdemo daemon stop`，在客户端执行 `unset FLOWDEMO_URL`。

## 什么时候需要 token

默认监听 `http://127.0.0.1:8080`。设置 `FLOWDEMO_TOKEN` 后，所有远程调用都需要令牌，包括健康检查。对外监听及启用网页均需令牌。

使用 `openssl rand -hex 32` 生成私有令牌，在两个终端使用相同的值。CLI 读取启动目录中的 `.env`。凭据不要提交到代码仓库。

**终端 A 启动服务**

```sh
# Optional on loopback. Authentication is required for non-loopback listeners.
export FLOWDEMO_TOKEN="<same-private-token>"
flowdemo start service.host=127.0.0.1 service.port=8080
```

**终端 B 验证 CLI 和 HTTP**

```sh
export FLOWDEMO_TOKEN="<same-private-token>"
flowdemo greet name=Flow
curl -H "Authorization: Bearer $FLOWDEMO_TOKEN" --json '{"name":"Flow"}' http://127.0.0.1:8080/jobs/greet
```

MCP 连接 `http://127.0.0.1:8080/mcp` 时提供 Bearer 令牌。缺少令牌或错误令牌会返回 HTTP 401。进程内 SDK 无需服务凭据。

远程部署时先配置鉴权，再设置 `service.host=0.0.0.0`。客户端使用实际主机名并通过受保护的连接访问。

## 管理 FlowLLM 服务

用 `pip install flowllm` 安装，或复用[源码环境](../start/quickstart.md)中的参考应用。应用名决定了 `FLOWLLM_TOKEN` 和 `FLOWLLM_URL`，请为每个服务单独设置凭据。

### 1. 选择工作区和端口

接着上例操作时，先在启动目录执行 `flowdemo daemon stop` 释放端口。下面的 curl 示例假设本机免鉴权。若保留鉴权，给 curl 加上 `-H "Authorization: Bearer $FLOWLLM_TOKEN"`。

```sh
flowllm start workspace.root=.flowllm service.host=127.0.0.1 service.port=8080
```

在终端 B 运行 `flowllm health_check` 和 `flowllm version`，也可以用 `curl --json '{}' http://127.0.0.1:8080/jobs/version`。HTTP、SSE 和 MCP 共用一个端口。

| 位置 | 保存内容 |
| --- | --- |
| `<工作区>/daemon/<instance>/state.db` | 任务记录、调度暂停与维护状态等 |
| `<工作区>/daemon/<instance>/endpoint.json` | 本地管理连接信息，限制访问并避免分享 |
| `<工作区>/logs/<实例>/app.log` | Daemon 与 Worker 日志 |
| 同一日志目录的 `tasks/<task_id>.log` | 单个任务的输出 |

共享工作区的实例使用各自的 `workspace.instance`，同一机器上的端口也要分开。相对路径从启动目录解析。在另一个终端从同一目录运行 `flowllm daemon status`。切换到下面的运维示例前先运行 `flowllm daemon stop`。

### 2. 开启需要的管理工具

管理工具默认不公开。为服务端和管理终端设置相同的 `FLOWLLM_TOKEN`。本地试用可用 `openssl rand -hex 32` 生成临时值。令牌不要写入配置文件或提交到 Git。

```sh
flowllm start jobs.manage_service.expose=true \
  jobs.machine_status.expose=true \
  jobs.manage_jobs.expose=true
```

**管理终端**

```sh
flowllm health_check
flowllm manage_service action=status
flowllm machine_status 'sections=["cpu","memory","gpu"]'
flowllm manage_jobs action=list
```

持有令牌即可使用全部公开操作。在不受信任的网络中请隐藏管理任务，通过本机守护进程命令管理服务。

### 3. 查看和覆盖重启参数

先用 `get_launch` 查看启动参数。下例省略 `cli_args` 和 `env`，沿用上次成功启动的设置。等 `flowllm health_check` 返回 `ready=true` 且 `worker_id` 更新后，再做下一步。

```sh
flowllm manage_service action=get_launch
flowllm daemon restart
flowllm daemon status
```

要改变启动参数，先核对 `get_launch` 的返回值。每个字段按整组替换。

| 传给 `restart` 的字段 | 省略 | 传入新映射 | 传入 `{}` |
| --- | --- | --- | --- |
| `cli_args` | 保留启动参数 | 重新列出仍要用的 `config`、端口和 Job 开关等 | 清空命令行覆盖项 |
| `env` | 保留可编辑的变量 | 重列仍需保留的变量，敏感值可原样使用 `{"keep":true}` | 清空可编辑的变量 |

例如，只传 `cli_args.logging.level=INFO` 会丢掉上一步命令中的 `jobs.manage_service.expose=true`，下一步的 `drain` 将无法远程调用。重启或故障恢复时会重新读取选中的 YAML。预检失败时，原 Worker 继续服务。

如果原工作进程停止后才发现新端口被占用，恢复时会丢弃这次失败的 CLI 覆盖参数。如果端口写在 YAML 里，每次重试仍会读取该端口。重试耗尽后服务保持离线。释放端口或修正 YAML 后，在同一工作区运行 `flowllm daemon restart`。切换工作区请先停止守护进程，再启动服务。

守护进程首次启动时确定可修改的环境变量名，包括最初的 `service.token_env` 和应用在 `launch_env` 中声明的变量。重启时可以在这个范围内切换令牌变量。`get_launch` 会隐藏当前和曾用令牌的值。

### 4. 维护与重启

在设置相同令牌的终端 B 操作。

```sh
WORKER_ID=$(flowllm health_check | python -c 'import json, sys; print(json.load(sys.stdin)["worker_id"])')
flowllm manage_service action=drain expected_worker_id="$WORKER_ID"
flowllm health_check
```

等待状态同步。排空后 `alive` 仍可为真，`ready` 会变为假。新业务请求返回 HTTP 503（`draining`）。此时仍可调用 `health_check`、`version`、`help` 和已获授权的管理工具。已有独立 Task 可继续运行。维护状态会跨 Worker 重启保留。

```sh
flowllm manage_service action=resume expected_worker_id="$WORKER_ID"
flowllm manage_service action=restart expected_worker_id="$WORKER_ID"
flowllm daemon status
```

Worker 重启期间可使用返回的 ID 执行 `flowllm daemon status restart_id=ID` 查询进度。HTTP 恢复后再运行 `flowllm health_check`，确认 `ready=true` 且 `worker_id` 已变化。如果未收到响应，先检查当前 Worker ID，避免重复重启。运行中的 Task 保留原环境。

### 5. HTTP 不可用时

在服务启动目录执行。

| 目的 | 命令 |
| --- | --- |
| 查看状态 | `flowllm daemon status` |
| 替换 Worker | `flowllm daemon restart` |
| 停止整个服务 | `flowllm daemon stop` |

使用自定义工作区时，带上原来的 `workspace.root=...` 或 `config=app.yaml`。工作进程重启不会终止托管任务。关闭守护进程会结束托管任务，手动任务仍由自己的 CLI 管理。

[管理参数表](../reference/builtin-jobs.md)
