# FlowLLM 中文文档

[English](../en/index.md)

用 Python 定义一个工具，让人和 Agent 通过 CLI、MCP、HTTP 或 Python SDK 调用。FlowLLM 还能根据应用配置生成 `SKILL.md`，告诉 Agent 有哪些工具、参数怎么填。

## 从你的任务开始

| 我想… | 从这里开始 | 完成后可以… |
| --- | --- | --- |
| 第一次运行 FlowLLM | [快速开始](getting-started/01-quickstart.md) | 确认服务已就绪 |
| 写一个自己的工具 | [开发第一个工具](getting-started/02-first-tool.md) | 运行和修改问候工具 `demo` |
| 给 Agent 生成使用说明 | [生成 Skill](getting-started/03-skill.md) | 生成中文或英文 `SKILL.md` |
| 在 Agent 中调用工具 | [接入 Agent](getting-started/04-agent.md) | 通过 CLI 或 MCP 得到 `Hello, Flow!` |

## 开发应用

先看[核心概念与架构](architecture.md)，了解一次请求怎样从入口走到 Python 代码。

| 指南 | 适用场景 |
| --- | --- |
| [Step 与组件](guides/01-steps.md) | 校验输入、传递中间结果、复用客户端 |
| [Job 与调度](guides/02-jobs.md) | 普通请求、流式响应、后台循环和定时执行 |
| [独立任务](guides/03-tasks.md) | 提交长任务，跟踪进度，在 Worker 重启后继续查询 |
| [嵌入已有应用](guides/04-embedding.md) | 在宿主进程中调用 Job，共用日志与资源 |
| [插件开发](guides/05-plugins.md) | 把一组能力打包，让多个应用按需启用 |

## 查参数与管理服务

| 参考 | 内容 |
| --- | --- |
| [调用接口](reference/01-api.md) | 四种入口、返回值、SSE、错误码 |
| [配置参考](reference/02-configuration.md) | 预设、覆盖顺序、环境变量、角色和权限 |
| [内置工具与参数](reference/03-builtin-jobs.md) | 10 个内置 Job、对应 Step、32 个管理动作 |
| [部署与服务管理](operations/01-deployment.md) | 工作区、鉴权、排空、重启、停止 |
| [监控与问题排查](operations/02-observability.md) | 就绪检查、资源、日志、事件与故障定位 |

[项目首页](../../README_ZH.md) · [开发与贡献](contributing.md) · [FlowApp 示例源码](../flowapp/)
