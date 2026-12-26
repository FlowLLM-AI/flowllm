# 配置参考

[English](../../en/reference/configuration.md)

将示例保存为 `app.yaml`。另见[默认配置](../../defaults.yaml)。

```yaml
workspace:
  root: .flowdemo-test
  instance: demo-local
service:
  port: 8090
  mcp: {prefix: demo_}
  web:
    enabled: true
    role: viewer
    read_only: true
    auth: {type: anonymous}
jobs:
  version: {expose: false}
skill:
  language: zh
```

```sh
flowdemo config check --config app.yaml
flowdemo config explain --config app.yaml --role viewer --path jobs.version.expose
flowdemo start --config app.yaml
```

打开 `http://127.0.0.1:8090/`。另一终端执行 `flowdemo greet --config app.yaml name=Flow`。页面可以调用 `greet` 和 `languages`，MCP 列出 `demo_greet`、`demo_languages` 和三个带前缀的内置工具，隐藏 `demo_version`。用 `flowdemo daemon stop --config app.yaml` 停止服务。

## 配置从哪里来

Python 声明 `Application.modules`、`profiles` 和包资源。YAML 选择已声明的 `profile`、已注册实现和已安装插件。`config check` 校验依赖、调度、角色、凭据和静态资源，无需启动服务。`config explain` 列出允许访问的 Job 和字段来源，省略字段值。

依次加载框架默认值、受管与运维能力、插件默认值、应用预设、应用默认值、部署类型默认值、部署文件和 CLI 覆盖项。对象递归合并，列表、单个具名角色、令牌映射整体替换。重复的 YAML 键报错。重启 Worker 会复用已生成的运行计划。修改 YAML 后需停止并重新启动服务。

## 应用与 Skill

```python
from flowllm import Application, AppSpec, Profile, Settings


class Options(Settings):
    model: str = "baseline"


class Demo(Application):
    spec = AppSpec("demo", "1", settings_model=Options)
    profiles = {"online": Profile(), "offline": Profile()}
```

`Demo(profile="offline", app={"model": "test"})` 让 Step 和 Task 通过 `ctx.settings.model` 读取配置。`Profile(modules=(training,))` 可追加模块。`AppSpec.defaults`、`Profile.defaults` 和 `AppSpec.presets` 引用包内资源，例如 `flowdemo:default.yaml`。

`Profile.settings_model` 可按部署方式覆盖 `AppSpec.settings_model`。例如在线服务要求配置模型清单，离线服务可以拒绝这个字段。工作进程与 Task 子进程都按所选模型解析 `app`。

`workspace.root` 默认为启动目录的 `.<应用名>`。`workspace.resource_dir` 默认是该目录下的 `resource`。`workspace.instance` 默认由应用名和主机名组成，共享工作区需分配各自唯一的 ID。`workspace.state_root` 可单独改变 `daemon/<实例>` 和 `logs/<实例>` 所在的根目录。任务产物仍放在业务根目录的 `tasks/<类型>/<ID>`。升级到 0.4.6 时使用新实例，旧版无版本号的状态库会被拒绝。

`skill.language`、`skill.description`、`skill.examples`、`skill.templates` 控制[指南生成](../guide/skill.md)。`job_history_limit` 默认在当前 Worker 为每个 Job 保留 100 条记录。

## Job 配置

```yaml
jobs:
  report:
    mode: json
    effect: read
    expose: false
    steps: [{backend: version_step}]
schedules:
  morning:
    job: report
    cron: "0 9 * * 1-5"
    timezone: Asia/Shanghai
```

Step 和组件使用注册名 `backend`、类型明确的 `settings` 和按名称引用的 `refs`。输入使用一个请求模型或 `parameters`。默认返回 `json`，`stream` 用于 SSE。`enabled: false` 停用 Job。可取消的 JSON Job 指定 `cancellable: true`。[提交任务](../concepts/tasks.md)需指定 `effect: submit` 和 `tasks: [counter]`。[调度](../concepts/jobs.md)单独配置。

## 服务、角色与环境变量

Job 的 `enabled` 和 `expose` 默认都为 `true`。通常只写需要关闭的开关。`enabled` 决定能否执行，`expose` 决定能否从 CLI、HTTP、网页和 MCP 调用。服务还会检查调用者的权限。

| 用途 | YAML 写法 | CLI 和 HTTP | MCP |
| --- | --- | --- | --- |
| 普通查询 | 两项都省略 | 返回 JSON | 可调用 |
| 内部调用 | `expose: false` | 不开放 | 不开放 |
| 完全停用 | `enabled: false` | 不可执行 | 不可执行 |
| 流式输出 | `mode: stream` | CLI 逐行输出，HTTP 返回 SSE | 不开放 |

`expose: false` 保留 SDK 和定时器调用，`run JOB` 也会遵守这个开关。`enabled: false` 连内部执行也停用。定时器只能引用已启用的 JSON Job。

内置管理 Job 在预设中设置了 `expose: false`。要开放某一项，需显式覆盖该值。例如，`jobs.manage_service.expose=true` 允许管理员通过 CLI、HTTP 或 MCP 管理服务。Agent 使用同一套权限。见[部署指南](../guide/deployment.md)。

`service.mcp.enabled: false` 关闭整个服务的 MCP。`path` 设置连接路径，`prefix` 设置工具名前缀。对外监听时应配置鉴权并使用安全传输。

```yaml
service:
  token_env: FLOWLLM_TOKEN
  web:
    enabled: true
    role: viewer
    read_only: true
    auth: {type: basic, username: studio, password_env: STUDIO_PASSWORD}
access:
  anonymous: null
  roles:
    viewer:
      jobs: {greet: {}, languages: {}}
  tokens: {READER_TOKEN: viewer}
```

`service.token_env` 指定管理员令牌变量。具名令牌各有独立身份，绑定一个角色。无令牌时本机使用 `access.anonymous` 指定的角色，内置 public 角色含四个系统查询，FlowDemo 增加两个问候接口。配置任一令牌后，服务和 MCP 都需要 Bearer 认证。详见[部署](../guide/deployment.md)。

Web 默认关闭。`AppSpec.web_assets` 声明包内资源，或用 `service.web.static_dir` 指向包含 `index.html` 的目录。页面、静态文件和 `POST /api/{job}` 共用 Web 登录。匿名页面仅允许在本机显式启用。只读角色仅接受声明 `read` 的 JSON Job，拒绝管理、提交和写入。业务代码仍要保证查询对数据只读。

`service.web.max_body_bytes` 限制每次 `/api/` 请求的字节数，默认 1048576。业务 Step 若支持按目标授权，需要声明 `supports_targets = True` 并逐项调用 `ctx.caller.allows(job, target=...)`。

## CLI 环境变量

启动服务、本地单次执行和远程 CLI 调用都会从当前目录开始，最多向上查找五层，只读取最近的 `.env`。只在可信目录运行这些命令。直接导入 Python SDK 不会加载文件。独立的 curl 和 MCP 客户端仍需自行提供令牌。

每行使用 `KEY=value`。支持空行、注释、单引号、双引号和可选的 `export ` 前缀。值按字面读取，不展开变量或运行命令。避免将密钥写入命令行、YAML 和版本库。

优先级从高到低为 `--env-file` 指定的覆盖文件、启动时的进程环境、自动发现的 `.env`、应用默认值。覆盖文件必须存在。`service.port=8090` 这类参数仍按原规则覆盖 YAML。

```sh
flowdemo start --env-file private.env service.port=8090
```

守护进程记住起始目录、文件路径、进程环境和合并后的启动配置。重启 Worker 时重新读取相同路径。若启动时没有找到文件，后续会检查启动目录的 `.env`。删除普通变量后新 Worker 不会继承旧值。见[重启与令牌轮换](../guide/deployment.md)。

## 守护进程与日志

| 字段 | 默认值 | 含义 |
| --- | --- | --- |
| `daemon.cpu` / `daemon.gpu` | `null` | 每个 Daemon 可分配的 CPU、GPU 总量 |
| `daemon.max_running` / `daemon.max_queued` | 8 / 100 | 同时运行及额外排队的 Task 数 |
| `daemon.history_limit` | 1000 | 清理时保留的已结束、可清理任务记录数量上限 |
| `daemon.retention_days` / `daemon.failure_days` | 7 / 30 | 普通终态与失败记录的保留天数 |
| `daemon.dedup_days` | 30 | 请求键保留周期，已删除任务的过期键可清理 |
| `daemon.cleanup_interval` | 21600 | 自动清理间隔，单位为秒 |
| `daemon.drain_timeout` / `daemon.startup_timeout` | 15 / 45 | 等待 Worker 停止与启动的秒数 |
| `logging.level` | `INFO` | `DEBUG`、`INFO`、`WARNING`、`ERROR` |
| `logging.max_file_mb` / `logging.backup_count` | 50 / 5 | 单文件大小限制与应用日志轮转份数 |
| `logging.total_limit_mb` / `logging.task_retention_days` | 1024 / 7 | 日志总量清理阈值与任务日志保留天数 |

[配置模型与校验](../../../flowllm/schema/config.py) · [内置 Job 与参数](builtin-jobs.md) · [文档首页](../index.md)
