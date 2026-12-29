# 编写 Agent Skill

[English](../../en/guide/skill.md)

用简短的手写指南说明操作流程。当前服务的命令和输入参数可以直接查询。让 Agent 调用前，先确认开放范围。

![通过在线帮助核对手写指南](../../figure/skill.svg)

## 检查服务

在终端 A [启动 FlowDemo](../start/quickstart.md#从源码安装并体验-flowdemo)。终端 B 先运行 `flowdemo help` 列出任务，再查看问候任务的参数。

<!-- example inspect -->

```sh
flowdemo help name=greet
```

确认 `parameters.properties.language.enum` 包含 `en` 和 `zh`。使用 MCP 时，检查当前连接的工具列表以确认实际工具名。

## 安装一个文件

在 Agent 的技能目录中将以下内容保存为 `flowdemo/SKILL.md`。重新加载技能，并另行配置 CLI 或 MCP 访问方式。

<!-- example excerpt -->

```markdown
---
name: flowdemo
description: 需要用指定语言问候某人时使用 FlowDemo。
---

先运行 `flowdemo languages` 查看支持的语言代码。
中文问候用 `flowdemo greet name=Flow language=zh`。
把 Flow 换成用户指定的姓名。转述工具实际返回的问候语。
使用 MCP 时调用 `languages`，参数为 {}，然后调用 `greet`，参数为 {"name":"Flow","language":"zh"}。
```

用新会话验证。让 Agent 用中文问候 Lin，在[调用记录](agents.md)里应看到先查语言、再传 `name=Lin` 和 `language=zh`。如果结果仍是 Flow，检查 Skill 是否把示例姓名当成了固定值。令牌只保存在 Agent 的环境变量中。

[任务接口](../reference/interfaces.md)
