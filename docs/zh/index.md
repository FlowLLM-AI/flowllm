# FlowLLM 中文文档

[English](../en/index.md)

用 Python 开发一次应用，通过 CLI、MCP、HTTP 或 Python SDK 调用。根据应用配置一键生成 `SKILL.md`，让 Agent 了解命令、参数和示例。

## 从 FlowDemo 开始

| 指南 | 你将学会 |
| --- | --- |
| [快速开始](getting-started/01-quickstart.md) | 安装并启动 FlowDemo，在另一个终端检查就绪状态、发起问候 |
| [启动参数与鉴权](operations/01-deployment.md) | 修改端口和工作区，选择本机免鉴权或令牌访问 |
| [四种接入方式](reference/01-api.md) | 用 CLI、MCP、HTTP 或进程内 SDK 调用同一个 `greet` |
| [开发第一个应用](getting-started/02-first-app.md) | 让两个 Job 共用一个组件，并对外提供服务 |
| [生成 Skill](getting-started/03-skill.md) | 为应用生成中文或英文使用指南 |
| [接入 Agent](getting-started/04-agent.md) | 让 Agent 查询可用语言，再选择语言问候用户 |

## 开发应用

[核心概念与架构](architecture.md) · 从客户端追踪一次请求到 Python 代码。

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
| [内置 Job 与参数](reference/03-builtin-jobs.md) | 10 个内置 Job、对应 Step、32 个管理动作 |
| [部署与服务管理](operations/01-deployment.md) | 工作区、鉴权、排空、重启、停止 |
| [监控与问题排查](operations/02-observability.md) | 就绪检查、资源、日志、事件与故障定位 |

[项目首页](../../README_ZH.md) · [开发与贡献](../../CONTRIBUTING_ZH.md) · [FlowDemo 示例源码](../../flowdemo/)
