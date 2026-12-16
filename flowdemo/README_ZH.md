# FlowDemo

[English](README.md)

FlowDemo 是用 FlowLLM 开发的双语问候应用。`languages` 和 `greet` 两个 Job 共用一个 [Greeter 组件](flowdemo/greetings.py)和一份[应用配置](flowdemo/default.yaml)。

## 本地运行

在 FlowLLM 仓库根目录安装框架和示例应用。

```sh
pip install -e . -e ./flowdemo
```

```sh
flowdemo start job=languages
flowdemo start job=greet name=Flow language=zh
```

第一个 Job 返回 `["en", "zh"]`，第二个返回 `你好，Flow！`。

## 接入 Agent

```sh
flowdemo start job=build_skill language=zh --output skills/flowdemo/SKILL.md
flowdemo start
```

将自动生成的 `skills/flowdemo/` 复制到 Agent 的技能目录。允许 Agent 执行 `flowdemo` 命令，或连接 `http://127.0.0.1:8080/mcp`。用 `flowdemo daemon stop` 停止服务。

[开发第一个应用](../docs/zh/getting-started/02-first-app.md) · [CLI、MCP、HTTP 和 Python SDK](../docs/zh/reference/01-api.md)
