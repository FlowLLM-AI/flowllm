# 安装与启动

[English](../../en/start/quickstart.md)

两条路线任选一条。在 Linux 或 macOS 上打开两个终端，使用同一个 Python 3.11+ 环境。下面的示例无需模型或 API Key。

## 用 pip 安装并运行 FlowLLM

如果只想运行参考应用，选择这条路线。发布包包含 Machine 插件和内置 Job。FlowDemo 和 News 随仓库里的示例项目提供，需要按下面的源码路线另行安装。

在终端 A 安装发布包并启动服务，保持终端运行。

<!-- example release -->

```sh
pip install flowllm
flowllm start
```

在终端 B 进入相同目录，使用同一个 Python 环境。服务默认监听 `http://127.0.0.1:8080`。

<!-- example verify -->

```sh
flowllm health_check --json
flowllm version
flowllm help
```

先确认 `answer.ready` 为 `true`，再核对版本和公开 Job 列表。默认开放 `health_check`、`version` 和 `help`，主机指标仍为内部可用。

在终端 B 停止服务，释放 8080 端口。

<!-- example stop -->

```sh
flowllm daemon stop
```

要查询本机内存使用情况，参见[查询主机指标](../guide/machine.md)。只运行发布包时可以跳过后续示例。

## 从源码安装并体验 FlowDemo

要修改应用或运行示例，直接走这条路线，无需先安装发布包。在终端 A 的独立环境里同时安装参考应用（`.`）和示例项目（`./examples`）。后者提供 `flowdemo` 命令和可选的 News 插件。

两个包都依赖 `reme-ai[core]>=0.5.0,<0.6`。使用本地构建的 ReMe 时，参见[开发环境](../../../CONTRIBUTING_ZH.md)。

<!-- example setup -->

```sh
git clone https://github.com/FlowLLM-AI/flowllm.git
cd flowllm
pip install -e . -e ./examples
```

<details>
<summary>虚拟环境、uv 和其他安装方式</summary>

如果已经进入仓库根目录，可以按需只安装示例，或额外安装开发工具。

| 场景 | 安装命令 | 说明 |
| --- | --- | --- |
| 指定 Python 环境 | `python -m pip install -e ./examples` | 使用当前 `python` 对应的 pip |
| 新建虚拟环境 | `python3 -m venv .venv && source .venv/bin/activate && pip install -e ./examples` | 终端 B 也要在仓库根目录执行 `source .venv/bin/activate` |
| 已安装 uv | `uv pip install -e ./examples` | 在已激活的虚拟环境中安装 |
| 普通安装 | `pip install ./examples` | 安装源码副本，修改源码后需要重新安装 |
| 开发和测试 | `pip install -e '.[dev]' -e ./examples` | 同时安装测试、类型检查和格式化工具 |

</details>

## 在终端 A 启动 FlowDemo

<!-- example start -->

```sh
flowdemo start
```

保持终端 A 运行。服务默认监听 `http://127.0.0.1:8080`，本机无需令牌，工作区为启动目录下的 `.flowdemo/`。

<details>
<summary>更换端口、工作区、鉴权和 YAML 配置</summary>

**换地址、工作区或令牌**

每次选一行。在终端 A 启动后，去终端 B 执行同一行的命令。要复用同一个端口或工作区，先在终端 A 按 `Ctrl+C` 停止当前服务。

| 场景 | 终端 A 启动 | 终端 B 调用 |
| --- | --- | --- |
| 显式指定默认地址 | `flowdemo start service.host=127.0.0.1 service.port=8080` | `flowdemo greet name=Flow` |
| 8080 已被占用 | `flowdemo start service.port=8090` | `FLOWDEMO_URL=http://127.0.0.1:8090 flowdemo greet name=Flow` |
| 同时运行第二个实例 | `flowdemo start workspace.root=.demo2 service.port=8091` | `FLOWDEMO_URL=http://127.0.0.1:8091 flowdemo greet name=Flow` |
| 用 JSON 一次设置多个字段 | `flowdemo start 'service={"host":"127.0.0.1","port":8090}'` | `FLOWDEMO_URL=http://127.0.0.1:8090 flowdemo greet name=Flow` |
| 启用令牌鉴权 | `FLOWDEMO_TOKEN='<token>' flowdemo start` | `FLOWDEMO_TOKEN='<token>' flowdemo greet name=Flow` |
| 自定义服务端令牌变量 | `DEMO_TOKEN='<token>' flowdemo start service.token_env=DEMO_TOKEN` | `FLOWDEMO_TOKEN='<token>' flowdemo greet name=Flow` |

`FLOWDEMO_URL` 填服务根地址，省略 `/jobs/greet` 和 `/mcp`。命令前的变量只对这一次调用生效。想让后续命令都使用 8090，在终端 B 运行 `export FLOWDEMO_URL=http://127.0.0.1:8090`，恢复默认时运行 `unset FLOWDEMO_URL`。

鉴权示例中，用 `openssl rand -hex 32` 生成一次随机值，把两边的 `<token>` 都换成这个值。最后一行只改了服务端的变量名，客户端仍读取 `FLOWDEMO_TOKEN`。跨机器访问需要鉴权，见[部署与鉴权](../guide/deployment.md)。

<details>
<summary>同时更换端口、指定工作区并启用鉴权</summary>

终端 A 在独立工作区启动服务。

```sh
FLOWDEMO_TOKEN='<token>' flowdemo start service.host=127.0.0.1 service.port=8090 workspace.root=.demo2
```

终端 B 使用同一个令牌。下面的 CLI 和 HTTP 调用都会返回 `你好，Flow！`。

```sh
export FLOWDEMO_URL=http://127.0.0.1:8090
export FLOWDEMO_TOKEN='<token>'
flowdemo greet name=Flow language=zh
curl -H "Authorization: Bearer $FLOWDEMO_TOKEN" --json '{"name":"Flow","language":"zh"}' "$FLOWDEMO_URL/jobs/greet"
```

MCP 客户端连接 `http://127.0.0.1:8090/mcp`，用同一个 Bearer 令牌调用 `greet`，传入 `{"name":"Flow","language":"zh"}`。[接口参考](../reference/interfaces.md#mcp)中的 Python MCP 示例会直接读取上面的环境变量。

用完后，在启动目录执行 `flowdemo daemon stop workspace.root=.demo2`，再在终端 B 执行 `unset FLOWDEMO_URL FLOWDEMO_TOKEN`。

</details>

**选择公开的任务**

| 场景 | 终端 A 启动 | 效果 |
| --- | --- | --- |
| 离线检查 | `flowdemo config check` | 校验配置，不监听端口 |
| 隐藏任务 | `flowdemo start jobs.app.languages.expose=false` | 本地和远程 CLI、HTTP、MCP 都不能调用 `languages`。SDK 仍可调用 |
| 更换 MCP 路径 | `flowdemo start service.mcp.path=/tools` | MCP 客户端连接 `http://127.0.0.1:8080/tools` |
| 给 MCP 工具加前缀 | `flowdemo start service.mcp.prefix=demo_` | MCP 调用 `demo_greet`，CLI 和 HTTP 仍用 `greet` |
| 关闭 MCP | `flowdemo start service.mcp.enabled=false` | 仍可用 CLI 和 HTTP 调用 `greet` |

<details>
<summary>用 YAML 保存配置，再从命令行覆盖端口</summary>

把下面的内容保存为仓库根目录下的 `app.yaml`。两个终端都从该目录执行命令。

```yaml
extends:
  - default
workspace:
  root: .demo2
service:
  port: 8090
  mcp:
    prefix: demo_
jobs:
  app.languages:
    expose: false
```

| 场景 | 终端 A 启动 | 终端 B 调用 |
| --- | --- | --- |
| 使用配置文件 | `flowdemo start config=app.yaml` | `flowdemo greet --url http://127.0.0.1:8090 name=Flow` |
| 覆盖端口 | `flowdemo start config=app.yaml service.port=8091` | `FLOWDEMO_URL=http://127.0.0.1:8091 flowdemo greet name=Flow` |

启动时命令行参数覆盖 YAML。远程调用时 `--url` 优先于 `FLOWDEMO_URL`。在启动目录运行 `flowdemo daemon stop config=app.yaml` 停止服务。[更多配置](../reference/configuration.md)

</details>

</details>

## 在终端 B 调用 `greet`

在终端 B 进入刚克隆的 `flowllm/` 目录，使用终端 A 的 Python 环境。

<!-- example run -->

```sh
flowdemo greet name=Flow
```

CLI 输出 `Hello, Flow!`。加 `--json` 可查看[完整响应](../reference/interfaces.md#响应字段)。两个参数都可选。`name` 默认为 `flowllm`，`language` 默认为 `en`，也可以选 `zh`。

<details>
<summary>试试不同的名字、语言和文件输出</summary>

| 场景 | 命令 | `answer` 或文件内容 |
| --- | --- | --- |
| 全部使用默认值 | `flowdemo greet` | `Hello, flowllm!` |
| 只改语言 | `flowdemo greet language=zh` | `你好，flowllm！` |
| 指定英文 | `flowdemo greet name=Flow language=en` | `Hello, Flow!` |
| 指定中文 | `flowdemo greet name=Flow language=zh` | `你好，Flow！` |
| 名字包含空格 | `flowdemo greet 'name=Flow User'` | `Hello, Flow User!` |
| 把数字当作名字 | `flowdemo greet 'name="123"'` | `Hello, 123!` |
| 保存问候语 | `flowdemo greet name=Flow --output greeting.txt` | 文件内容为 `Hello, Flow!` |
| 不启动服务，直接运行一次 | `flowdemo run greet name=Flow language=zh` | `你好，Flow！` |
| 本地运行并保存结果 | `flowdemo run greet name=Flow --output greeting.txt` | 写入 `greeting.txt` 后退出 |

CLI 会先把 `key=value` 中的值当作 JSON 解析。如果名字全是数字，请保留数字两边的双引号。`name` 不能为空。默认配置下，可用 `flowdemo help name=greet` 查看参数，用 `flowdemo languages` 查看支持的语言。

</details>

### 接下来可以做什么

在 [FlowDemo](../../../examples/README_ZH.md) 里对照 CLI、HTTP、MCP 和 Python 的调用，也可以[试试网页](web.md)。[接入 Agent](../guide/agents.md) 前，先在终端 B 查看在线参数。

```sh
flowdemo help name=greet
```

### 查看状态与停止

在服务启动目录执行。自定义工作区时加上相同的 `workspace.root=…`。

```sh
flowdemo daemon status
flowdemo daemon stop
```

[开发第一个应用](../developers/first-app.md) · [编写 Skill](../guide/skill.md) · [文档首页](../index.md)
