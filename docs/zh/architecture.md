# 核心概念与架构

[English](../en/architecture.md)

[FlowApp](../flowapp/flowapp/__init__.py) 把一段 Python 问候逻辑开放成 `demo` 工具。无论 Agent 通过 MCP 传入 `{"name":"Flow"}`，还是人在终端运行 `flowapp demo name=Flow`，最终执行的都是 `DemoStep.execute()`。

![CLI、HTTP 和 MCP 共用 HttpService，进程内 SDK 直接进入 Application。JobManager 调用 demo，DemoStep 生成问候语。](../figure/architecture.svg)

## 一次请求如何执行

| 谁负责 | 在问候示例里做什么 |
| --- | --- |
| Service | HTTP 服务接收 `POST /demo` 或挂载在 `/mcp` 的工具调用，验证身份和可见范围 |
| Application | 持有本次应用的配置、注册表、组件和 Job 管理器 |
| Job | `demo` 校验 `name`，按顺序执行配置中的 Step |
| Step | 每次调用新建 `DemoStep`，读取名字，省略时使用 `flowllm` |
| Response | `answer` 保存问候语，`metadata` 包含本次调用的信息 |

一次调用拥有独立的上下文。多个 Step 可共享这次调用的中间结果。返回时，框架补上执行 ID 和耗时。详见[调用接口](reference/01-api.md)。

`flowapp build skill` 会读取同一份配置和参数模型，生成供 Agent 查阅的说明。实际发起调用的是 Agent 选择的客户端。

## 应用从哪里获得能力

1. **注册**。每个应用先注册内置后端，再运行 `AppSpec.register`，加载已选插件。配置里的 `backend` 用于选取实现。
2. **装配**。框架合并配置并冻结注册表，解析组件依赖和 Step 引用。组件依赖成环或类型不匹配会提前报错。
3. **启动**。先启动被依赖的组件。开启调度器的实例还会启动后台和定时 Job。
4. **退出**。停止调度循环，关闭事件分发，再按启动的相反顺序释放组件。借用的资源由宿主负责关闭。

## 选择运行方式

| 需求 | 入口 | 生命周期 |
| --- | --- | --- |
| 在终端验证一次逻辑 | `flowapp start job=demo name=Flow` | 创建应用，执行一次后退出 |
| 在已有程序中调用 | `async with FlowApp() as app` | 宿主管理，默认不开端口、不启动调度器 |
| 为多个客户端提供服务 | `flowapp start` | Daemon 管理 Worker，Worker 提供 HTTP、MCP 并运行调度器 |
| 执行需要独立进程的计算 | 应用注册 `BaseTask` 后提交 | Daemon 单独管理任务进程，重启 Worker 时可继续运行 |

**Job 和 Task 怎么选？** 一次查询、流式回答或定时检查，直接使用 Job。计算可能持续数小时，且需要在 Worker 重启后保持执行时，使用独立 Task。后台和定时 Job 仍在 Worker 内执行。

[Step 与组件](guides/01-steps.md) · [进程关系](operations/01-deployment.md) · [文档首页](index.md)
