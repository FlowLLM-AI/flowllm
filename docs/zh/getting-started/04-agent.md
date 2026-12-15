# 接入 Agent

[English](../../en/getting-started/04-agent.md)

## 1. 准备工具和说明

[安装 FlowApp](01-quickstart.md)。省略 `language=zh` 生成英文版。

```sh
flowapp build skill language=zh
flowapp start
```

将 `skills/flowapp/` 复制到 Agent 的技能目录，重新加载技能。

## 2. 选择一种调用方式

### CLI

在 Agent 使用的终端中验证命令。

```sh
flowapp demo name=Flow
```

找不到命令时，检查 `command -v flowapp`。服务在另一台机器时，将 Agent 环境中的 `FLOWLLM_URL` 设为服务根地址，CLI 会自动拼接 `/demo`。

### MCP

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

在调用记录中核对 `name=Flow` 和返回的 `Hello, Flow!`。若没有工具调用，检查 Skill 加载情况和执行权限。

| 现象 | 检查方法 |
| --- | --- |
| Agent 只看到了 `version`、`help`、`health_check` | 确认启动的是 `flowapp start`，并连接到它的端口 |
| 工具显示为 `flowapp_demo` | 核对 `service.mcp.prefix` 和客户端别名，按连接实际列出的名称调用 |
| 找得到工具，调用失败 | 查看 `metadata.error`，确认令牌、参数类型和必填字段 |
| 示例结束 | 回到同一工作区执行 `flowapp daemon stop` |

[生成 Skill](03-skill.md) · [接口参考](../reference/01-api.md) · [文档首页](../index.md)
