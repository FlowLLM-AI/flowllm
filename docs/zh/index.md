# 认识 FlowLLM

[English](../en/index.md)

FlowLLM 能把 Python 代码变成命令行工具、HTTP 接口和 MCP 工具。其他 Python 程序也能直接调用同一份代码。我们用一句问候来看看它是怎么工作的。

[FlowDemo](../../flowdemo/README_ZH.md) 是用 FlowLLM 写的示例应用。应用提供的每个操作叫作一个 **Job**。这里有两个业务 Job，`languages` 列出可用语言，`greet` 按姓名和语言生成问候。它们共用一个 [Python 组件](../../flowdemo/flowdemo/greetings.py)。

![通过 CLI、MCP、HTTP 和 Python SDK 调用同一个 greet，还能为 Agent 生成使用指南。](../figure/flowllm-design-animated.svg)

## 快速开始

[安装与启动](start/quickstart.md) · 在终端 A 执行 `flowdemo start`，终端 B 执行 `flowdemo greet name=Flow`，就能看到 `Hello, Flow!`。另一个命令 `flowllm start` 启动的是框架内置应用。

- [FlowDemo 示例](../../flowdemo/README_ZH.md) · 换一种语言，比较四种调用方式。
- [体验 Web 页面](start/web.md) · 在浏览器提交表单，再从终端核对结果。

## 工作原理

- [核心概念与架构](concepts/architecture.md) · 追踪请求怎样从客户端到达 Python 代码。
- [Step 与组件](concepts/steps.md) · 让多个请求共享资源，各自保存中间结果。
- [Job 与调度](concepts/jobs.md) · 选择一次返回、流式输出或定时执行。
- [独立任务](concepts/tasks.md) · 在 Worker 重启后继续追踪耗时计算。

## 使用手册

- [自动生成 Skill](guide/skill.md) · 按当前权限导出 `SKILL.md`。
- [接入 Agent](guide/agents.md) · 配置 CLI 或 MCP，核对实际调用记录。
- [部署与服务管理](guide/deployment.md) · 设置工作区、端口和鉴权，维护或重启服务。
- [监控与问题排查](guide/troubleshooting.md) · 检查就绪状态，追踪一次失败的请求。

## 开发者

- [开发第一个应用](developers/first-app.md) · 从问候示例出发，发布自己的 Job。
- [嵌入已有应用](developers/embedding.md) · 在宿主进程复用资源和日志。
- [插件开发](developers/plugins.md) · 将功能打包，供多个应用按需启用。
- [项目 README](../../README_ZH.md) · 了解项目定位与相关应用。
- [开发与贡献](../../CONTRIBUTING_ZH.md) · 准备开发环境并运行检查。

## API 参考

- [调用接口](reference/interfaces.md) · 查阅 CLI、HTTP、MCP、Python SDK、响应字段、SSE 和错误码。
- [配置参考](reference/configuration.md) · 查询预设、覆盖顺序、环境变量和角色权限。
- [内置 Job 与参数](reference/builtin-jobs.md) · 查找系统查询、管理动作及其参数。
