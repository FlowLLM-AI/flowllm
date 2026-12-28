# 配置参考

[English](../../en/reference/configuration.md)

这个例子需要[从源码安装 FlowDemo](../start/quickstart.md#从源码安装并体验-flowdemo)。单独运行 `pip install flowllm` 可以安装参考应用并使用它的 [Machine 配置](../guide/machine.md)。

保存为 `app.yaml`。此例继承 [FlowDemo 默认配置](../../../examples/flowdemo/builtin/config/default.yaml)。[FlowLLM 默认配置](../../../flowllm/builtin/config/default.yaml)选择 Machine 插件。两个应用共享[框架默认配置](https://github.com/agentscope-ai/ReMe/blob/2aaccbc5da113cd813ae5f73f0cf898691d8f4a3/reme/app/builtin/config/default.yaml)。

```yaml
extends:
  - default
workspace:
  root: .flowdemo-test
  resource_dir: inputs
  state_root: .flowdemo-run
  instance: demo-local
service:
  port: 8090
  mcp:
    prefix: demo_
  web:
    enabled: true
jobs:
  app.languages:
    expose: false
language: zh
```

在两个终端设置相同的 `FLOWDEMO_TOKEN`，浏览器登录时使用用户名 `studio` 和该令牌。

```sh
flowdemo config check config=app.yaml
flowdemo config explain config=app.yaml --path workspace.resource_dir
flowdemo config explain config=app.yaml --path jobs.app.languages.expose
flowdemo start config=app.yaml
```

打开 `http://127.0.0.1:8090/`。终端 B 运行 `flowdemo greet --url http://127.0.0.1:8090 name=Flow`。MCP 列出 `demo_greet` 和带前缀的三个内置任务，`languages` 仅供内部使用。用 `flowdemo daemon stop config=app.yaml` 停止服务。

## 配置从哪里来

`Application.backends` 列出直接定义 `@register` 实现的 Python 模块。`Application.defaults` 指向打包的 YAML 资源，例如 `flowdemo:builtin/config/default.yaml`。[FlowDemo 应用](../../../examples/flowdemo/core/application.py) 用 `web_assets` 声明静态文件。

1. 省略 `config` 时读取应用提供的默认文件。指定文件后读取该文件。需要叠加在默认配置上时，文件内写 `extends: [default]`，或者在命令行使用 `config=default,app.yaml`。
2. 多个配置文件按顺序合并插件选择。命令行传入 `plugins='["news"]'` 可整体替换选择，`plugins='[]'` 表示不选插件。框架展开 `requires`，每个依赖只加载一次。
3. 按框架默认、插件默认、应用文件、命令行覆盖的顺序应用设置。映射递归合并，列表整体替换，重复的 YAML 键会报错。覆盖已有声明时使用完整名，例如 `app.languages`、`builtin.manage_service` 或 `news.news_report`。
4. `config check` 检查引用、凭据和选中的资源，不启动服务。`config explain` 显示开放的任务、时间表和指定字段的来源。

FlowLLM 和 FlowDemo 使用 `Application` 默认的 `RuntimeConfig`。Step 和 Task 通过 `ctx.config` 读取生效的配置。`jobs.app.languages` 中的 `app` 表示这个 Job 由应用声明。

需要应用专有的字段时，继承 `RuntimeConfig`，在应用类中用 `config_model` 指定新类型。要增加共享路径，继承 `Workspace`，并将新类型用于配置的 `workspace` 字段。单个组件的参数放在 `components.<类型>.<实例名>.settings`，由组件的 `settings_model` 校验，通过 `self.settings` 读取。

## 配置参考表

| 设置 | 作用 |
| --- | --- |
| `language` | 帮助语言，`en` 为英文，`zh` 为中文 |
| `workspace` | 应用共享目录和服务实例。用 `root`、`resource_dir`、`state_root` 和 `instance` 配置 |
| `components` | 按类型分组的实例，使用 `backend`、`settings` 和 `refs` |
| `jobs` | 声明有顺序的 `steps`、双语说明及请求 `defaults` |
| `enabled` | 开启或关闭任务或时间表 |
| `expose` | 是否开放本地与远程 CLI、HTTP 和 MCP 调用，默认开启 |
| `cancel_on_disconnect` | 客户端断开后是否取消任务，默认开启 |
| `lock_group` | 同组的 Job 共用一把锁。锁被占用时，手动调用返回 `busy`，定时调用会等待 |
| `job_history_limit` | 当前 Worker 为每个 Job 保留的历史条数，默认 100 |
| `schedules` | 设置 `job` 和 `params`。用 `cron` 或 `interval_seconds` 定时，或用 `wake_on` 监听事件。可同时配置一种定时方式和事件 |
| `on_start` | 设为 `true` 时启动后立即按时间表参数调用一次。指定 Job 名时以空参数执行该初始化 Job |
| `coalesce_seconds` | 合并短时间内的多次通知，默认 0 秒。参见[事件示例](../concepts/jobs.md) |

请求模型提供字段类型、约束和默认值。任务可以通过 `defaults` 覆盖默认值。把下面的片段加入已有的 `jobs` 映射，可改变缺省姓名。

```yaml
app.greet:
  defaults:
    name: Lin
```

配置中的 `${NAME}` 读取启动环境。若变量不存在，预检失败。`${NAME:-fallback}` 在变量缺失或为空时使用备用值。在 YAML 里引用密钥时只写变量名。

## 服务、工作区和网页

- `service.host` 和 `service.port` 默认为 `127.0.0.1:8080`。对外监听前需要设置鉴权。有效令牌可调用全部公开任务，不会开放内部任务。
- `service.mcp.enabled` 默认开启。`service.mcp.path` 默认为 `/mcp`。前缀仅改变 MCP 工具名。
- `service.web.enabled` 需要令牌和含 `index.html` 的静态资源。浏览器采用 Basic 认证，用户名为 `studio`。HTTP 和 MCP 使用 Bearer 认证。
- `workspace.root` 保存应用数据。`workspace.resource_dir` 默认为 `resource`，必须位于工作区内。上例将资源写入 `.flowdemo-test/inputs`。
- `workspace.state_root` 保存守护进程状态和日志，默认与 `workspace.root` 相同。每个服务使用独立的 `workspace.instance`。上例将日志写入 `.flowdemo-run/logs/demo-local`。
- `root` 和 `state_root` 的相对路径都以启动目录为基准。省略或设为 `null` 表示使用默认值，空字符串会报错。

## CLI 环境变量

CLI 读取启动目录中的 `.env`。仅导入 Python 包不会加载该文件。

每行使用 `KEY=value`。支持空行、注释、单引号、双引号和可选的 `export ` 前缀。值按字面读取，不展开变量或运行命令。避免将密钥写入命令行、YAML 和版本库。

优先级从高到低为 `--env-file` 指定的覆盖文件、启动时的进程环境、自动发现的 `.env`、应用默认值。覆盖文件必须存在。尝试下方命令前，把仓库根目录的 `example.env` 复制为 `private.env`，在其中设置 `FLOWDEMO_URL=http://127.0.0.1:8090`。客户端调用也使用 `--env-file private.env`。`service.port=8090` 这类参数仍按原规则覆盖 YAML。

```sh
flowdemo start --env-file private.env service.port=8090
```

守护进程记住启动环境和命令行参数。重启可覆盖已声明的环境变量和命令行设置。预检与恢复见[部署指南](../guide/deployment.md)。

## 守护进程与日志

| 字段 | 默认值 | 含义 |
| --- | --- | --- |
| `daemon.history_limit` | 1000 | 清理时保留的已结束、可清理任务记录数量上限 |
| `daemon.retention_days` / `daemon.failure_days` | 7 / 30 | 普通终态与失败记录的保留天数 |
| `daemon.cleanup_interval` | 21600 | 自动清理间隔，单位为秒 |
| `daemon.drain_timeout` / `daemon.startup_timeout` | 15 / 45 | 等待 Worker 停止与启动的秒数 |
| `logging.level` | `INFO` | `DEBUG`、`INFO`、`WARNING`、`ERROR` |
| `logging.max_file_mb` / `logging.backup_count` | 50 / 5 | 单文件大小限制与应用日志轮转份数 |
| `logging.total_limit_mb` / `logging.task_retention_days` | 1024 / 7 | 日志总量清理阈值与任务日志保留天数 |

[配置模型与校验](https://github.com/agentscope-ai/ReMe/blob/2aaccbc5da113cd813ae5f73f0cf898691d8f4a3/reme/app/schema/config.py) · [内置 Job 与参数](builtin-jobs.md) · [文档首页](../index.md)
