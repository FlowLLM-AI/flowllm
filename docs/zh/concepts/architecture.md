# 核心概念与架构

[English](../../en/concepts/architecture.md)

[安装 FlowDemo](../start/quickstart.md#从源码安装并体验-flowdemo) 后，试试 `flowdemo greet name=Flow`。[应用入口](../../../examples/flowdemo/core/application.py) 的 `defaults` 指向[默认配置](../../../examples/flowdemo/builtin/config/default.yaml)，它选择 `greeting` 插件。[清单](../../../examples/flowdemo/plugins/greeting/plugin.yaml) 的 `defaults.jobs.greet.steps` 引用 `greet_step`，[问候模块](../../../examples/flowdemo/plugins/greeting/steps/greetings.py) 注册了这个 Step。

![CLI、HTTP 和 MCP 共用 HttpService，进程内 SDK 直接进入 Application。JobManager 调用 greet，GreetStep 生成问候语。](../../figure/architecture.svg)

## 一次请求如何执行

终端 A 运行 `flowdemo start`，终端 B 运行 `flowdemo greet name=Flow --json`。用响应中的 `metadata.job` 和 `answer` 对照下表。

| 谁负责 | 在问候示例里做什么 |
| --- | --- |
| Service | HTTP 服务接收 `POST /jobs/greet` 或挂载在 `/mcp` 的工具调用，验证身份和可见范围 |
| 应用 | `FlowDemo` 继承 `FlowLLMApp`，每个实例持有自己的配置、注册表、组件和 Job 管理器 |
| Job | `greet` 校验 `name` 和 `language`，按顺序执行配置中的 Step |
| Step | 每次调用新建一个 `GreetStep`，读取本次请求的姓名和语言 |
| Component | `LocalGreeter` 按语言选择问候语。`LanguagesStep` 从同一个组件读取语言列表 |
| Response | `answer` 保存问候语，`metadata` 包含本次调用的信息 |

一个任务里的 Step 共享校验后的输入和中间值。[响应元数据](../reference/interfaces.md)包含执行 ID 和耗时。用 `flowdemo help` 查看开放的任务。

## 代码放在哪里

先看改动会影响谁。比如要加一种主机采样方式，只需给 [Machine](../developers/plugins.md) 增加一个后端。任务名、输入校验和四个调用入口可以共用。

| 要做的事 | 改哪里 |
| --- | --- |
| 创建一个应用 | 继承 [FlowLLMApp](../../../flowllm/core/application.py)，用 `app_name` 定义应用身份，用 `defaults` 选择自己的默认配置。 |
| 决定启用哪些插件 | 在[应用配置](../../../flowllm/builtin/config/default.yaml)里选择插件。在[插件清单](../../../flowllm/plugins/machine/plugin.yaml)里声明实现模块和插件自己的默认值。 |
| 定义任务的输入和执行顺序 | [schema](../../../flowllm/plugins/machine/schema/machine.py) 校验请求。[Step](../../../flowllm/plugins/machine/steps/machine_status.py) 读取 `ctx.request` 并调用组件。Job 配置决定 Step 顺序。 |
| 在请求间共享状态或替换实现 | [BaseMachine](../../../flowllm/plugins/machine/components/machine/base.py) 管理缓存和并发。[LocalMachine](../../../flowllm/plugins/machine/components/machine/local.py) 读取本机指标。Step 用 `Ref(BaseMachine)` 声明依赖。 |

应用开发者从 [flowllm](../../../flowllm/__init__.py) 导入公共类型，从 [flowllm.core](../../../flowllm/core/__init__.py) 导入命令行解析器、服务和客户端。包入口只负责导出。通用的注册、调度和进程管理由 `reme-app` 提供。

## 应用从哪里获得能力

1. **注册。** 创建或恢复运行计划时，框架注册内置实现，并加载已启用[插件](../developers/plugins.md)清单的 `backends` 指定的模块。应用通过 `FlowLLMApp.backends` 提供模块对象。每个应用的注册表只收集选中模块直接定义且标有 `@register` 的类。
2. **装配**。框架合并配置并冻结注册表，解析组件依赖和 Step 引用。组件依赖成环或类型不匹配会提前报错。
3. **启动**。先启动被依赖的组件。开启调度器的实例还会启动间隔和 Cron 定时器。
4. **退出**。停止调度循环，关闭事件分发，再按启动的相反顺序释放组件。每个应用独立管理自己的组件。

## 选择运行方式

| 需求 | 入口 | 生命周期 |
| --- | --- | --- |
| 为多个客户端提供服务 | `flowdemo start` | Daemon 管理 Worker，Worker 提供 HTTP、MCP 并运行调度器 |
| 在终端验证一次逻辑 | `flowdemo run greet name=Flow` | 创建应用，执行一次后退出 |
| 在已有程序中调用 | `async with FlowDemo() as app` | 宿主管理，默认不开端口、不启动调度器 |
| 独立进程计算 | `flowdemo task help` 列出可直接执行的任务 | 手动任务跟随 CLI。定时任务由守护进程管理，可跨工作进程重启。|

[进程关系](../guide/deployment.md)
