# FlowDemo

[English](README.md)

**FlowDemo** 是一个可以直接动手改的 FlowLLM 小应用。先查它支持哪些语言，再向一个人问好。改一行模板，就能在终端和 Agent 的工具调用里看到同一句新问候。

[应用类](flowdemo/core/application.py)继承 `FlowLLMApp`，[默认配置](flowdemo/builtin/config/default.yaml)选择 Greeting。示例包还带有一个可以单独试用的 News 插件。

![通过 CLI、HTTP、MCP 和 Python SDK 调用同一个问候 Job](../docs/figure/flowllm-design-animated.svg)

## 🚀 快速开始

在 Linux 或 macOS 上打开两个终端，都进入 FlowLLM 仓库根目录，使用同一个 Python 3.11+ 环境。请确保 8080 端口空闲，或按[安装与端口指南](../docs/zh/start/quickstart.md)换一个端口。

### 1. 安装 FlowDemo

FlowDemo 随仓库提供。在终端一任选一种方式安装它依赖的 FlowLLM。

**从 PyPI 安装 FlowLLM，编辑本地示例**

```sh
pip install -e ./examples
```

**从源码安装 FlowLLM，同时编辑框架和示例**

```sh
pip install -e . -e ./examples
```

### 2. 启动 FlowDemo

在终端一启动服务，保持运行。

```sh
flowdemo start
```

### 3. 验证服务

在终端二发出第一句问候。

```sh
flowdemo greet name=Flow
```

预期输出 **Hello, Flow!** 这次调用 `greet` 使用的是默认语言。

### 5 分钟示例 · 换一种语言

在终端二 查看运行中服务接受的参数。

```sh
flowdemo help name=greet
```

先列出语言代码，再指定中文。

```sh
flowdemo languages
flowdemo greet name=Flow language=zh
```

第一条返回 `["en", "zh"]`，第二条输出 `你好，Flow！`。还可以试试下面几种输入。

| 命令 | 观察结果 |
| --- | --- |
| `flowdemo greet` | 省略姓名时得到 `Hello, flowllm!` |
| `flowdemo greet name=Lin language=zh --json` | `answer` 是 `你好，Lin！`，`metadata.job` 是 `greet` |
| `flowdemo greet name=Flow language=fr` | 法语未通过输入校验，命令以非零状态退出 |

## 🔌 让 Agent 试一次

让 Agent 可以运行命令行，或[通过 MCP 接入](../docs/zh/guide/agents.md)。[示例 Skill](../docs/zh/guide/skill.md) 说明了两次调用的顺序。

> 请用 FlowDemo 查询支持的语言，再用中文问候 Lin。

确认 Agent 先调用 `languages`，再把 `name=Lin` 和 `language=zh` 传给 `greet`。把回复与上面的 JSON 结果对照。完成后，在终端二 执行 `flowdemo daemon stop`。

## 🧩 顺着一句问候读代码

| 你想改什么 | 从这里开始 |
| --- | --- |
| 允许输入的姓名和语言 | [GreetRequest](flowdemo/plugins/greeting/schema/greet.py) |
| 每个 Job 交给哪个 Step | [Greeting 清单](flowdemo/plugins/greeting/plugin.yaml) |
| 请求如何传给组件 | [GreetStep 和 LanguagesStep](flowdemo/plugins/greeting/steps/greetings.py) |
| 实际返回的问候语 | [LocalGreeter](flowdemo/plugins/greeting/components/greeter/local.py) |

把 `LocalGreeter` 里的中文模板改成 `欢迎，{name}！`。在本地执行 `flowdemo run greet name=Flow language=zh`，就能看到 `欢迎，Flow！`。

## 📰 再试一个插件

给 News 三个来源标签。下面的命令只为这一次调用选择 News，应用的默认配置保持原样。

```sh
flowdemo run 'plugins=["news"]' news_report 'sources=["A","B","A"]'
```

结果是 `{"A": 2, "B": 1}`。接下来可以看[两个应用如何加载同一个插件](../docs/zh/start/news.md)。

## 📚 继续探索

[CLI、HTTP、MCP 和 Python SDK](../docs/zh/reference/interfaces.md) · [启用网页表单](../docs/zh/start/web.md) · [开发自己的应用](../docs/zh/developers/first-app.md)
