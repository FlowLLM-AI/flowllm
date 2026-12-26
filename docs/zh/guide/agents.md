# 接入 Agent

[English](../../en/guide/agents.md)

让 Agent 在终端或 MCP 客户端中调用 FlowDemo。最后通过调用记录，确认它找到了哪些工具、实际传入了哪些参数。

## 1. 启动服务并生成 Skill

[安装 FlowDemo](../start/quickstart.md)。如果还没有服务，在终端 A 运行以下命令。

```sh
# HTTP  http://127.0.0.1:8080
# MCP   http://127.0.0.1:8080/mcp
# 可选：本机默认免鉴权。启用鉴权时取消下一行注释并替换令牌
# export FLOWLLM_TOKEN="<your-private-token>"

# 地址和端口均可选。使用默认值时可简写为 flowdemo start
flowdemo start service.host=127.0.0.1 service.port=8080
```

在终端 B 设置 Agent 的访问凭证并生成指南。

```sh
# 可选：改了地址或端口时，填服务根地址
# export FLOWLLM_URL="http://127.0.0.1:8080"
# 仅在服务启用鉴权时必填，使用服务端认可的令牌
# export FLOWLLM_TOKEN="<your-private-token>"

flowdemo build_skill language=zh --output skills/flowdemo/SKILL.md
```

将 `skills/flowdemo/` 复制到 Agent 的技能目录，重新加载技能。默认在本机免鉴权。启用鉴权后，CLI 需要 `FLOWLLM_TOKEN`，MCP 需要对应的 Bearer Token。若使用受限角色，生成指南时需允许 `build_skill`。

## 2. 选择一种调用方式

### CLI

在 Agent 使用的终端中验证命令。

<!-- example agent -->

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

连接后刷新工具列表。FlowDemo 的[示例配置](../../../flowdemo/flowdemo/default.yaml)向 MCP 发布 `greet` 和 `languages`。若 Agent 在容器中运行，改用从容器可访问的地址，并按[部署指南](deployment.md)配置访问权限。

### 管理类 Job

Agent 可以通过 CLI 或 MCP 调用已开放且获得授权的管理 Job。使用同一份凭证生成 Skill，查看允许的动作。只需查询状态时，用 `health_check`，或通过[角色配置](deployment.md)授权 `manage_jobs` 的部分动作。开放 `manage_service` 后，管理员可执行包括重启在内的 Worker 管理操作。

## 3. 验证实际调用

> 用 FlowDemo 查一下支持哪些语言，然后用中文问候 Flow。

在调用记录中确认 `languages` 返回 `["en", "zh"]`，`greet` 返回 `你好，Flow！`。若没有工具调用，检查 Skill 加载情况和执行权限。

| 现象 | 检查方法 |
| --- | --- |
| Agent 只看到了 `version`、`help`、`health_check`、`build_skill` | 确认启动的是 `flowdemo start`，并连接到它的端口 |
| 工具显示为 `flowdemo_greet` | 核对 `service.mcp.prefix` 和客户端别名，按连接实际列出的名称调用 |
| 找得到工具，调用失败 | 查看 `metadata.error`，确认令牌、参数类型和必填字段 |
| 示例结束 | 回到同一工作区执行 `flowdemo daemon stop` |

[生成 Skill](skill.md) · [接口参考](../reference/interfaces.md) · [文档首页](../index.md)
