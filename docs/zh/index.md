# 认识 FlowLLM

[English](../en/index.md)

FlowLLM 是一个 Python 应用框架。第一次使用时，先选一个应用。`flowllm` 随发布包安装，`flowdemo` 是仓库里的示例。两条命令启动的是不同服务，默认都监听 8080。

| 要完成的事 | 安装方式 | 第一次验证 |
| --- | --- | --- |
| 启动本地参考服务 | `pip install flowllm` | 终端 A 运行 `flowllm start`，终端 B 运行 `flowllm health_check --json` |
| 弄懂一个 Job 的执行过程 | [从源码安装](start/quickstart.md#从源码安装并体验-flowdemo) | 运行 `flowdemo start` 后，`flowdemo greet name=Flow` 返回 `Hello, Flow!` |
| 两个应用共用一个插件 | [安装带 News 的源码示例](start/news.md) | 对同一列表计数，两边结果相同 |

[FlowDemo](../../examples/README_ZH.md) 是用 `flowllm` 写的示例应用。应用提供的每个操作叫作一个 **Job**。默认启用两个业务 Job，`languages` 列出可用语言，`greet` 按姓名和语言生成问候。它们共用一个 [Python 组件](../../examples/flowdemo/plugins/greeting/components/greeter/local.py)。

![同一问候任务的四种调用方式](../figure/flowllm-design-animated.svg)

## 快速开始

[安装与启动](start/quickstart.md) · 使用发布包运行 FlowLLM，或从源码安装两个项目。切换应用前回到原启动目录停止服务，释放 8080 端口。

- [FlowDemo 示例](../../examples/README_ZH.md) · 换一种语言，比较四种调用方式。
- [在两个应用中复用 News](start/news.md) · 用同一组输入验证两个应用。
- [体验 Web 页面](start/web.md) · 在浏览器提交表单，再从终端核对结果。

## 工作原理

- [核心概念与架构](concepts/architecture.md) · 追踪请求怎样从客户端到达 Python 代码。
- [Step 与组件](concepts/steps.md) · 让多个请求共享资源，各自保存中间结果。
- [Job 与调度](concepts/jobs.md) · 选择一次返回、流式输出或定时执行。
- [独立任务](concepts/tasks.md) · 在 Worker 重启后继续追踪耗时计算。

## 使用手册

- [查询主机指标](guide/machine.md) · 选择需要的指标，对比两次采样。
- [接入 Agent](guide/agents.md) · 配置 CLI 或 MCP，核对实际调用记录。
- [编写 Agent Skill](guide/skill.md) · 教 Agent 如何使用服务命令。
- [部署与服务管理](guide/deployment.md) · 设置工作区、端口和鉴权，维护或重启服务。
- [监控与问题排查](guide/troubleshooting.md) · 检查就绪状态，追踪一次失败的请求。

## 开发者

- [开发第一个应用](developers/first-app.md) · 从问候示例出发，发布自己的 Job。
- [嵌入已有应用](developers/embedding.md) · 在宿主进程复用资源和日志。
- [插件开发](developers/plugins.md) · 将功能打包，供多个应用按需启用。
- [验证插件](developers/testing.md) · 检查安装包、启动计划和公开 Job。
- [项目 README](../../README_ZH.md) · 了解项目定位与相关应用。
- [开发与贡献](../../CONTRIBUTING_ZH.md) · 准备开发环境并运行检查。

## API 参考

- [调用接口](reference/interfaces.md) · CLI、HTTP、MCP、Python SDK、SSE、响应字段和错误码。
- [配置](reference/configuration.md) · 插件选择、配置覆盖、环境变量和开放范围。
- [内置 Job 与参数](reference/builtin-jobs.md) · 查找系统查询、管理动作及其参数。
