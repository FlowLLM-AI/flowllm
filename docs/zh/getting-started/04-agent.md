# 接入 Agent

[English](../../en/getting-started/04-agent.md)

让 Agent 回答「请用 FlowApp 问候 Flow」。需要给它一份工具说明和一个可用的调用入口。先[安装示例](01-quickstart.md)，下面使用默认配置。

## 1. 准备工具和说明

生成 Skill 并启动 FlowApp。要使用默认英文版，去掉第一条命令的 `language=zh`。若 FlowApp 已按默认配置运行，跳过第二条命令。

```sh
flowapp build skill language=zh
flowapp start
```

将 `skills/flowapp/` 整个目录放入 Agent 的技能目录。按宿主的方式重新加载，确认它能读到 `flowapp/SKILL.md`。

## 2. 选择一种调用方式

### Agent 可以执行命令

让 Agent 使用安装了 FlowApp 的 Python 环境。在它实际执行命令的终端试跑一次。

```sh
flowapp demo name=Flow
```

找不到命令时，检查 `command -v flowapp`。服务在另一台机器时，将 Agent 环境中的 `FLOWLLM_URL` 设为服务根地址，CLI 会自动拼接 `/demo`。

### Agent 支持 MCP

在 Agent 的 MCP 设置中添加一条连接。

| 设置 | 值 |
| --- | --- |
| 连接名 | `flowapp`，可自行命名 |
| 传输方式 | Streamable HTTP |
| 地址 | `http://127.0.0.1:8080/mcp` |
| 认证 | 本机默认无需令牌。服务启用认证后配置 Bearer Token |
| 工具及参数 | `demo`，传入 `{"name":"Flow"}` |

连接后刷新工具列表。FlowApp 的[示例配置](../../flowapp/flowapp/default.yaml)仅向 MCP 发布 `demo`。若 Agent 在容器中运行，改用从容器可访问的地址，并按[部署指南](../operations/01-deployment.md)配置访问权限。

## 3. 验证实际调用

> 请用 FlowApp 问候 Flow，直接返回工具的回答。

在 Agent 执行记录中确认它选择了一个入口，传入 `name=Flow`，并在 `success=true` 时读到了 `answer` 中的 `Hello, Flow!`。若只有自然语言回答，检查宿主是否加载了 Skill、是否授权执行命令或连接 MCP。

| 现象 | 检查方法 |
| --- | --- |
| Agent 只看到了 `version`、`help`、`health_check` | 确认启动的是 `flowapp start`，并连接到它的端口 |
| 工具显示为 `flowapp_demo` | 核对 `service.mcp.prefix` 和客户端别名，按连接实际列出的名称调用 |
| 找得到工具，调用失败 | 查看 `metadata.error`，确认令牌、参数类型和必填字段 |
| 示例结束 | 回到同一工作区执行 `flowapp daemon stop` |

[生成 Skill](03-skill.md) · [接口参考](../reference/01-api.md) · [文档首页](../index.md)
