# 快速开始

[English](../../en/getting-started/01-quickstart.md)

## 1. 安装并运行 FlowDemo

在 Linux 或 macOS 上用 Python 3.11 及以上版本运行。

**安装**

<!-- example setup -->

```sh
git clone https://github.com/FlowLLM-AI/flowllm.git
cd flowllm
pip install -e . -e ./flowdemo
```

**运行**

<!-- example run -->

```sh
flowdemo start job=greet name=Flow
```

**示例输出** · [完整响应](../reference/01-api.md#响应字段)

```json
{
  "success": true,
  "answer": "Hello, Flow!",
  "metadata": { "job": "greet" }
}
```

## 2. 启动应用服务

`start job=...` 执行一次后退出。要多次调用，在第一个终端中启动服务。

```sh
flowdemo start
```

在另一个终端中查询支持的语言，再用中文问候。

```sh
flowdemo languages
flowdemo greet name=Flow language=zh
```

两次调用的 `answer` 分别是 `["en", "zh"]` 和 `"你好，Flow！"`。用 `flowdemo health_check` 检查服务是否就绪。HTTP 和 MCP 共用 `http://127.0.0.1:8080`。[Python SDK](../reference/01-api.md#python-sdk) 可以直接在当前进程中运行同一个应用。

## 3. 生成 Agent 使用指南

```sh
flowdemo build_skill language=zh --output skills/flowdemo/SKILL.md
```

打开 `skills/flowdemo/SKILL.md` 查看命令和 MCP 工具。在启动服务的目录中运行 `flowdemo daemon stop` 停止服务。

下一步 → [开发第一个应用](02-first-app.md) · [文档首页](../index.md)
