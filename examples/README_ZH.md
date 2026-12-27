# FlowDemo

[English](README.md)

FlowDemo 是用 `reme.app` 开发的双语问候应用。`languages` 和 `greet` 两个 Job 共用一个 [Greeter 组件](flowdemo/core/components/greeter.py)和一份[应用配置](flowdemo/builtin/config/default.yaml)。

**源码示例。** `pip install flowllm` 只安装参考应用。要同时安装两个应用，参见[源码安装](../docs/zh/start/quickstart.md)。已有仓库源码时，下面的命令只安装示例包，包含可选的 News 插件。如果 FlowLLM 正在使用 8080 端口，请先到它的启动目录执行 `flowllm daemon stop`。

![FlowDemo 的问候任务有 CLI、HTTP、MCP 和 Python SDK 四个调用入口](../docs/figure/flowllm-design-animated.svg)

## 快速开始

在 Linux 或 macOS 上打开两个终端，使用同一个 Python 3.11+ 环境。安装 FlowDemo 时会自动安装 `reme-ai[core]>=0.5.0,<0.6`。

**1. 从 FlowLLM 仓库根目录安装**

```sh
pip install -e ./examples
```

**2. 在终端 A 启动 FlowDemo，保持运行**

```sh
flowdemo start
```

**3. 在终端 B 调用 `greet`**

```sh
flowdemo greet name=Flow
```

CLI 输出 `Hello, Flow!`。加 `--json` 可查看完整响应。[安装和启动选项](../docs/zh/start/quickstart.md)

## 换一种语言

终端 B 先检查应用支持的语言，然后切换问候语。

```sh
flowdemo languages
flowdemo greet name=Flow language=zh
```

第一条命令返回 `["en", "zh"]`。第二条命令输出 `你好，Flow！`。省略 `language` 时，默认使用英文。

## 验证输入和结果

| 想验证什么 | 在终端 B 运行 | 预期结果 |
| --- | --- | --- |
| 默认姓名 | `flowdemo greet` | `Hello, flowllm!` |
| 输入校验 | `flowdemo greet name=Flow language=fr` | 请求校验拒绝不支持的语言，CLI 返回非零状态 |
| 完整响应 | `flowdemo greet name=Flow --json` | `answer` 包含问候语，`metadata.job` 为 `greet` |

[四种调用方式](../docs/zh/reference/interfaces.md)演示如何从命令行、HTTP、MCP 和 Python SDK 调用同一个 Job。[浏览器示例](../docs/zh/start/web.md)使用同一套校验规则。

## 启用可选的 News 插件

[News](flowdemo/plugins/news/) 随 FlowDemo 一起安装。默认服务只提供问候和框架内置任务。在终端 B 单独运行一次统计，不影响终端 A 的服务。

```sh
flowdemo run 'plugins=["news"]' news_report 'sources=["A","B","A"]'
```

结果为 `{"A": 2, "B": 1}`。插件只统计请求中的数据。参见[插件教程](../docs/zh/developers/plugins.md)，了解如何在 FlowDemo 和 FlowLLM 服务中启用它。

## 接入 Agent

```sh
flowdemo help name=greet
```

参考[手写 Skill](../docs/zh/guide/skill.md) 告诉 Agent 如何使用。配置 CLI 或 MCP 接入后，请它先列出可用语言，再问候 Flow。

测试结束后，在启动目录执行 `flowdemo daemon stop`。

[启动参数与鉴权](../docs/zh/guide/deployment.md) · [开发第一个应用](../docs/zh/developers/first-app.md)
