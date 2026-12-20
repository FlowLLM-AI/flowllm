# 配置参考

[English](../../en/reference/02-configuration.md)

只需要修改个别参数时，可以直接用 `flowdemo start service.port=8090`。要复用配置，参照[完整默认配置](../../defaults.yaml)，将以下内容保存为 `app.yaml`。

```yaml
workspace_dir: .flowdemo-test
service:
  port: 8090
  mcp:
    prefix: flowdemo_
    jobs: [greet]
skill:
  language: zh
```

终端 A 选择一种启动方式。下面使用文件，命令行同名参数优先。

```sh
flowdemo start config=app.yaml
```

终端 B 在同一目录执行。若已设置 `FLOWLLM_URL`，它会覆盖文件中的客户端地址。

```sh
flowdemo health_check config=app.yaml
flowdemo greet config=app.yaml name=Flow
flowdemo build_skill config=app.yaml --output skills/flowdemo/SKILL.md
```

MCP 连接 `http://127.0.0.1:8090/mcp`，仅发布 `flowdemo_greet`。HTTP 仍可访问 `/greet` 和 `/languages`。用完后执行 `flowdemo daemon stop config=app.yaml`。

## 配置从哪里来

应用在 Python 中用 `modules` 选择业务模块。YAML 用 `backend` 引用 `@register` 声明的名字。比如 `backend: greet_step` 选择 Step，`greeter: default` 指向组件实例。配置中不能传入模块路径。

| 预设 | 加载条件 | 增加的 Job |
| --- | --- | --- |
| [default.yaml](../../../flowllm/builtin/config/default.yaml) | 所有应用 | `version`、`help`、`health_check`、`build_skill` |
| [operations.yaml](../../../flowllm/builtin/config/operations.yaml) | 选用 `presets: [operations]` | `manage_jobs`、`machine_status`、`manage_components`、`manage_plugins` |
| [managed.yaml](../../../flowllm/builtin/config/managed.yaml) | 受管模式自动加载 | `manage_task`、`manage_service` |

内置 Job 默认只对外开放 `version`、`help`、`health_check` 和 `build_skill`。

[加载器](../../../flowllm/config/loader.py)按以下顺序合并，后面的值优先。字典递归合并，列表整体替换。

1. 框架默认配置。
2. `presets` 列表中的运维预设和应用自定义预设，按列表顺序加载。
3. 受管模式的 `managed.yaml`。
4. `AppSpec.defaults` 指定的应用默认配置。
5. 已启用插件的 `application_defaults`，禁止重复注册同名 Job 或同类同名组件。
6. 应用初始化参数，或 CLI 的 `config=文件` 与命令行覆盖项。后者优先于文件。

`presets` 优先使用显式指定的列表，其次是应用默认值，最后是框架默认值。显式写 `[]` 可以清空继承的预设。加载器从合并后的配置中选择 `plugins`。配置模型拒绝未知字段。

字段默认值来自配置模型。预设只声明 Job、组件和覆盖项。在仓库根目录运行 `python -m flowllm.config > docs/defaults.yaml` 可重新生成参考文件。YAML 同一层有重复键时会提示文件和行号。拼错字段时 CLI 会指出 `service.porrt`，端口值越界时会指出 `service.port`。角色的 `machine_status.sections` 只能填[已有分区](03-builtin-jobs.md)，帮助和 MCP 只列出获准访问的分区。

## 应用与 Skill

| 字段 | 默认值 | 含义 |
| --- | --- | --- |
| `workspace_dir` | `null` | 默认为启动目录下的 `.<应用名>`。相对工作区路径从启动目录解析 |
| `resource_dir` | `resource` | 工作区下的资源子目录。配置为 `data/feeds` 时，应用与独立 Task 都从 `paths.resource` 取得 `<workspace_dir>/data/feeds`。禁止绝对路径和 `..` |
| `presets`、`plugins` | `[]` | 预设名列表、启用的插件名列表 |
| `timezone` | `UTC` | Cron 使用的时区，如 `Asia/Shanghai` |
| `job_history_limit` | `100` | 每个 Job 保留的已结束记录数，0 表示不保留 |
| `skill.language` | `en` | 可选 `en` 或 `zh` |
| `skill.description` | 空字符串 | 应用用途与触发场景。中文描述放在应用语言文件的 `description` 中 |
| `skill.examples` | `{}` | 按 Job 原名配置 JSON 示例参数。本地生成时校验并用于 CLI 和 MCP 示例。远程生成时省略 |
| `skill.templates` | `{}` | 按应用版本和语言组织的引言。包内翻译由 Python 侧 `AppSpec.skill_locales` 指定，见[生成 Skill](../getting-started/03-skill.md) |
| `components` | `{}` | 按组件类型、实例名配置 `backend` 和构造参数 |
| `jobs` | 由预设合并 | 按原始 Job 名配置下表字段 |

## Job 配置

以下默认值针对新建的 Job。每个 Step 都写作 `{backend: 实现名, 参数名: 值}`，依赖用实例名引用。

FlowDemo 已为 `greet` 和 `languages` 设置 `enable_serve: true`，启动即可调用。新建 Job 要显式发布。未配置令牌时，只有本机可以匿名访问已发布且允许匿名的 Job。开启鉴权后，即使 `requires_auth=false` 也要提供有效令牌。

| `jobs.<name>` 下的字段 | 默认值 | 含义 |
| --- | --- | --- |
| `backend` | `base` | 内置支持 `base`、`stream`、`cron`、`background` |
| `description`、`description_zh` | 空字符串 | 工具描述、中文 Skill 描述 |
| `enabled` | `true` | 是否允许执行。关闭后仍需提供合法定义 |
| `enable_serve` | `false` | 是否允许通过服务发布 |
| `requires_auth` | `false` | 排除未配置令牌时的匿名调用 |
| `parameters` | `null` | 字典输入的 JSON Schema。任一 Step 声明了 `input_model` 时省略此项 |
| `steps` | `[]` | 非 Cron 必须指定非空执行步骤 |
| `init_steps`、`cron_steps` | `[]` | Cron 初始化可选，定时执行步骤必填 |
| `cron` | `null` | Cron 表达式，例如 `"0 9 * * *"` |
| `interval` | `1` | 后台循环成功后等待的秒数，须大于 0 |
| `lock_group` | `null` | 调度互斥组，未指定时使用 Job 名 |
| `cancellable` | `false` | 允许取消执行。流式和后台执行默认可取消 |

Job 名以英文字母开头，后续可用英文字母、数字和下划线。避免 `start`、`daemon`、`plugins`、`docs`、`redoc` 和 MCP 路径冲突。

## 服务、角色与环境变量

| 字段 | 默认值 | 含义 |
| --- | --- | --- |
| `service.host` / `service.port` | `127.0.0.1` / `8080` | 监听地址和端口 |
| `service.jobs` | `null` | HTTP 和 MCP 共同的 Job 名单 |
| `service.token_env` | `FLOWLLM_TOKEN` | 管理员令牌所在环境变量名，CLI 也从这里取值 |
| `service.mcp.enabled` / `service.mcp.path` | `true` / `/mcp` | 是否挂载 MCP 及挂载路径 |
| `service.mcp.prefix` | 空字符串 | 直接拼接在 Job 名前。仅限字母、数字、下划线、点和连字符，最终名称最多 128 字符 |
| `service.mcp.jobs` | `null` | 对 MCP 再做一层筛选 |
| `access.tokens` | `{}` | 令牌环境变量名到角色名的映射 |
| `access.roles` | `{}` | 每个角色的 `jobs` 指定可见 Job，可再限制 `actions`、`targets`、`sections` |

两个名单的 `null` 表示不额外限制，`[]` 表示全部隐藏。名单、角色和权限都写**原始 Job 名**。必须同时通过 `enabled`、`enable_serve`、名单和角色检查。MCP 只发布 `base`，且排除 `manage_service`。

`FLOWLLM_URL` 覆盖 CLI 连接的服务根地址，不改变监听地址。服务监听 `0.0.0.0` 或 `::` 时，CLI 默认连接本机回环地址，本地生成的 Skill 也使用该地址。远程生成的 Skill 省略地址。变量名见 [example.env](../../../example.env)。

只要配置了任意令牌，调用 HTTP 工具和连接 MCP 都要提供有效的 Bearer 令牌，包括查询 `help` 和 `health_check`。角色示例见[部署与鉴权](../operations/01-deployment.md)。

`targets` 对 `manage_jobs` 填 Job 名，对 `manage_task` 填任务类型，对 `manage_plugins` 填插件名，对 `manage_components` 填 `类型.实例名`（如 `machine.default`）。`machine_status` 用 `sections` 限制可查分区。省略过滤项表示不加这项限制。

## CLI 环境变量

从 0.4.5 起，启动服务、本地单次执行和远程 CLI 调用都会从当前目录开始，最多向上查找五层，只读取最近的 `.env`。只在可信目录运行这些命令。直接导入 Python SDK 不会加载文件。独立的 curl 和 MCP 客户端仍需自行提供令牌。

每行使用 `KEY=value`。支持空行、注释、单引号、双引号和可选的 `export ` 前缀。值按字面读取，不展开变量或运行命令。避免将密钥写入命令行、YAML 和版本库。

优先级从高到低为 `--env-file` 指定的覆盖文件、启动时的进程环境、自动发现的 `.env`、应用默认值。覆盖文件必须存在。`service.port=8090` 这类参数仍按原规则覆盖 YAML。

```sh
flowdemo start --env-file private.env service.port=8090
```

守护进程记住起始目录、文件路径、进程环境和合并后的启动配置。重启 Worker 时重新读取相同路径。若启动时没有找到文件，后续会检查启动目录的 `.env`。删除普通变量后新 Worker 不会继承旧值。见[重启与令牌轮换](../operations/01-deployment.md)。

## 守护进程与日志

| 字段 | 默认值 | 含义 |
| --- | --- | --- |
| `daemon.max_running` / `daemon.max_queued` | 8 / 100 | 同时运行及额外排队的 Task 数 |
| `daemon.history_limit` | 1000 | 清理时保留的已结束、可清理任务记录数量上限 |
| `daemon.retention_days` / `daemon.failure_days` | 7 / 30 | 普通终态与失败记录的保留天数 |
| `daemon.dedup_days` | 30 | 请求键保留周期，已删除任务的过期键可清理 |
| `daemon.cleanup_interval` | 21600 | 自动清理间隔，单位为秒 |
| `daemon.drain_timeout` / `daemon.startup_timeout` | 15 / 45 | 等待 Worker 停止与启动的秒数 |
| `logging.level` | `INFO` | `DEBUG`、`INFO`、`WARNING`、`ERROR` |
| `logging.max_file_mb` / `logging.backup_count` | 50 / 5 | 单文件大小限制与应用日志轮转份数 |
| `logging.total_limit_mb` / `logging.task_retention_days` | 1024 / 7 | 日志总量清理阈值与任务日志保留天数 |

[配置模型与校验](../../../flowllm/schema/config.py) · [内置 Job 与参数](03-builtin-jobs.md) · [文档首页](../index.md)
