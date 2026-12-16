# 接入 Agent

[English](../../en/getting-started/04-agent.md)

## 1. 启动 FlowDemo 并加载 Skill

[安装 FlowDemo](01-quickstart.md)。省略 `language=zh` 生成英文版。

```sh
flowdemo start job=build_skill language=zh --output skills/flowdemo/SKILL.md
flowdemo start
```

将 `skills/flowdemo/` 复制到 Agent 的技能目录，重新加载技能。

## 2. 选择一种调用方式

### CLI

在 Agent 使用的终端中验证命令。

```sh
flowdemo languages
flowdemo greet name=Flow language=zh
```

找不到命令时，检查 `command -v flowdemo`。服务在另一台机器时，将 Agent 环境中的 `FLOWLLM_URL` 设为服务根地址，CLI 会自动拼接 Job 名。

### MCP

| 设置 | 值 |
| --- | --- |
| 连接名 | `flowdemo`，可自行命名 |
| 传输方式 | Streamable HTTP |
| 地址 | `http://127.0.0.1:8080/mcp` |
| 认证 | 本机默认无需令牌。服务启用认证后配置 Bearer Token |
| 工具及参数 | 先用 `{}` 调用 `languages`，再用 `{"name":"Flow","language":"zh"}` 调用 `greet` |

连接后刷新工具列表。FlowDemo 的[示例配置](../../../flowdemo/flowdemo/default.yaml)向 MCP 发布 `greet` 和 `languages`。若 Agent 在容器中运行，改用从容器可访问的地址，并按[部署指南](../operations/01-deployment.md)配置访问权限。

## 3. 验证实际调用

> 用 FlowDemo 查一下支持哪些语言，然后用中文问候 Flow。

在调用记录中确认 `languages` 返回 `["en", "zh"]`，`greet` 返回 `你好，Flow！`。若没有工具调用，检查 Skill 加载情况和执行权限。

| 现象 | 检查方法 |
| --- | --- |
| Agent 只看到了 `version`、`help`、`health_check`、`build_skill` | 确认启动的是 `flowdemo start`，并连接到它的端口 |
| 工具显示为 `flowdemo_greet` | 核对 `service.mcp.prefix` 和客户端别名，按连接实际列出的名称调用 |
| 找得到工具，调用失败 | 查看 `metadata.error`，确认令牌、参数类型和必填字段 |
| 示例结束 | 回到同一工作区执行 `flowdemo daemon stop` |

[生成 Skill](03-skill.md) · [接口参考](../reference/01-api.md) · [文档首页](../index.md)
