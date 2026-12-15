# 核心概念与架构

[English](../en/architecture.md)

在 [FlowApp](../flowapp/flowapp/__init__.py) 中，终端命令 `flowapp demo name=Flow` 和 MCP 调用 `demo({"name":"Flow"})` 都会执行 `DemoStep.execute()`。

![CLI、HTTP 和 MCP 共用 HttpService，进程内 SDK 直接进入 Application。JobManager 调用 demo，DemoStep 生成问候语。](../figure/architecture.svg)

## 一次请求如何执行

| 谁负责 | 在问候示例里做什么 |
| --- | --- |
| Service | HTTP 服务接收 `POST /demo` 或挂载在 `/mcp` 的工具调用，验证身份和可见范围 |
| Application | 持有本次应用的配置、注册表、组件和 Job 管理器 |
| Job | `demo` 校验 `name`，按顺序执行配置中的 Step |
| Step | 每次调用新建 `DemoStep`，读取名字，省略时使用 `flowllm` |
| Response | `answer` 保存问候语，`metadata` 包含本次调用的信息 |

同一次调用的 Step 共享上下文。[响应元数据](reference/01-api.md)包含执行 ID 和耗时。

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

[Step 与组件](guides/01-steps.md) · [进程关系](operations/01-deployment.md) · [文档首页](index.md)
