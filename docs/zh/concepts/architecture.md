# 核心概念与架构

[English](../../en/concepts/architecture.md)

[FlowDemo](../../../flowdemo/flowdemo/__init__.py) 用一个 `Greeter` 组件完成两件事。`languages` 列出支持的语言，`greet` 按指定语言返回问候语。这两个操作都是 [Application](../../../flowllm/core/application.py) 里的 Job。

CLI 和 HTTP 通过 `/jobs/greet` 调用问候功能，MCP 通过 `/mcp` 访问同一个服务。Python SDK 可以在进程内直接调用应用。

![CLI、HTTP 和 MCP 共用 HttpService，进程内 SDK 直接进入 Application。JobManager 调用 greet，GreetStep 生成问候语。](../../figure/architecture.svg)

## 一次请求如何执行

在终端 A 执行 `flowdemo start`，终端 B 运行 `flowdemo greet name=Flow`。我们沿着这条命令看一次请求。

| 谁负责 | 在问候示例里做什么 |
| --- | --- |
| Service | HTTP 服务接收 `POST /jobs/greet` 或挂载在 `/mcp` 的工具调用，验证身份和可见范围 |
| Application | 持有本次应用的配置、注册表、组件和 Job 管理器 |
| Job | `greet` 校验 `name` 和 `language`，按顺序执行配置中的 Step |
| Step | 每次调用新建一个 `GreetStep`，读取本次请求的姓名和语言 |
| Component | `Greeter` 按语言选择问候语。`LanguagesStep` 从同一个组件读取语言列表 |
| Response | `answer` 保存问候语，`metadata` 包含本次调用的信息 |

同一次调用的 Step 共享上下文。[响应元数据](../reference/interfaces.md)包含执行 ID 和耗时。用 `flowdemo build_skill` 可以查看[当前身份可用的命令清单](../guide/skill.md)。

## 应用从哪里获得能力

1. **注册**。`@register` 只在类上记录后端名。每个应用实例先收集[内置模块](../../../flowllm/builtin/__init__.py)的实现，再收集 `Application.modules` 中各模块通过 `__all__` 导出的带标记的类，最后加载选定插件。同一类别和名字出现两次会报错并标明来源。
2. **装配**。框架合并配置并冻结注册表，解析组件依赖和 Step 引用。组件依赖成环或类型不匹配会提前报错。
3. **启动**。先启动被依赖的组件。开启调度器的实例还会启动间隔和 Cron 定时器。
4. **退出**。停止调度循环，关闭事件分发，再按启动的相反顺序释放组件。借用的资源由宿主负责关闭。

## 选择运行方式

| 需求 | 入口 | 生命周期 |
| --- | --- | --- |
| 为多个客户端提供服务 | `flowdemo start` | Daemon 管理 Worker，Worker 提供 HTTP、MCP 并运行调度器 |
| 在终端验证一次逻辑 | `flowdemo run greet name=Flow` | 创建应用，执行一次后退出 |
| 在已有程序中调用 | `async with FlowDemo() as app` | 宿主管理，默认不开端口、不启动调度器 |
| 执行需要独立进程的计算 | 应用注册 `BaseTask` 后提交 | Daemon 单独管理任务进程，重启 Worker 时可继续运行 |

[Step 与组件](steps.md) · [进程关系](../guide/deployment.md) · [文档首页](../index.md)
