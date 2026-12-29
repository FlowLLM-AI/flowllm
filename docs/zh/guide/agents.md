# 接入 Agent

[English](../../en/guide/agents.md)

让 Agent 在终端或 MCP 客户端中调用 FlowDemo。最后通过调用记录，确认它找到了哪些工具、实际传入了哪些参数。

## 1. 验证服务

按照[快速开始](../start/quickstart.md#从源码安装并体验-flowdemo)在终端 A 启动 `flowdemo start`。先在终端 B 核实服务对外提供的参数。

```sh
flowdemo help name=greet
```

检查 `language` 的取值是否包含 `zh`。受保护的服务还需要在 Agent 的环境里设置 `FLOWDEMO_TOKEN` 或配置 MCP Bearer 令牌。需要工作流说明时，安装[手写 Skill](skill.md) 并重新加载。

## 2. 选择一种调用方式

### CLI

在 Agent 使用的终端中验证命令。

<!-- example agent -->

```sh
flowdemo languages
flowdemo greet name=Flow language=zh
```

找不到命令时，检查 `command -v flowdemo`。服务在另一台机器时，将 Agent 环境中的 `FLOWDEMO_URL` 设为服务根地址，CLI 会自动拼接 Job 名。

### MCP

| 设置 | 值 |
| --- | --- |
| 连接名 | `flowdemo`，可自行命名 |
| 传输方式 | Streamable HTTP |
| 地址 | `http://127.0.0.1:8080/mcp` |
| 认证 | 本机默认无需令牌。服务启用认证后配置 Bearer Token |
| 工具及参数 | 先用 `{}` 调用 `languages`，再用 `{"name":"Flow","language":"zh"}` 调用 `greet` |

连接后刷新工具列表。FlowDemo 的[示例配置](../../../examples/flowdemo/plugins/greeting/plugin.yaml)向 MCP 发布 `greet` 和 `languages`。若 Agent 在容器中运行，改用从容器可访问的地址，并按[部署指南](deployment.md)配置访问权限。

### 管理类 Job

这个练习只用 `languages` 和 `greet`。保留[管理 Job](../reference/builtin-jobs.md) 的默认隐藏设置。开放 `manage_service` 会允许所有已获服务访问权的客户端重启 Worker。

## 3. 验证实际调用

> 用 FlowDemo 查一下支持哪些语言，然后用中文问候 Flow。

在调用记录中确认 `languages` 返回 `["en", "zh"]`，`greet` 返回 `你好，Flow！`。若没有工具调用，检查 Skill 加载情况和执行权限。

| 现象 | 检查方法 |
| --- | --- |
| 只看到 `version`、`help` 和 `health_check` | 检查地址，确认启动的是 `flowdemo` |
| 工具显示为 `flowdemo_greet` | 核对 `service.mcp.prefix` 和客户端别名，按连接实际列出的名称调用 |
| 找得到工具，调用失败 | 查看 `metadata.error`，确认令牌、参数类型和必填字段 |

验证完毕，在启动目录执行 `flowdemo daemon stop`。

[接口参考](../reference/interfaces.md)
