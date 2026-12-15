# 快速开始

[English](../../en/getting-started/01-quickstart.md)

先用内置的 `health_check` 验证服务。整个过程无需配置大模型或模型 API Key。

## 1. 在仓库根目录安装

在 Linux 或 macOS 上使用 Python 3.11+。还没下载源码时，先执行 `git clone https://github.com/FlowLLM-AI/flowllm.git` 和 `cd flowllm`。下面一条安装命令同时安装框架和后续教程使用的 [FlowApp 示例](../../flowapp/)。

```sh
pip install -e . -e ./docs/flowapp
flowllm start job=version
```

看到 `success` 为 `true`，`answer` 为应用版本号，就说明本地调用成功。这条命令执行完即退出。

- 只装框架用 `pip install -e .`。加上 `-e ./docs/flowapp` 才会安装 `flowapp` 命令。`-e` 让你修改示例代码后无需重装。
- 如果当前 Python 环境要求隔离安装，可先用 `python3 -m venv .venv` 创建虚拟环境，再执行 `source .venv/bin/activate` 后安装。

## 2. 启动服务

在终端 A 运行并保持窗口打开。

```sh
flowllm start
```

默认地址为 `http://127.0.0.1:8080`，同一服务在 `/mcp` 接受 MCP 连接。若已配置 `FLOWLLM_TOKEN`，请为客户端配置相同的凭证，见[部署指南](../operations/01-deployment.md)。

## 3. 检查运行中的服务

终端 B 进入同一个仓库目录，使用相同的 Python 环境。

```sh
flowllm help
flowllm help name=health_check
flowllm health_check
```

默认能看到 `version`、`help` 和 `health_check`。检查响应中的三个值。

| 字段 | 如何判断 |
| --- | --- |
| `success` | `true` 表示本次检查执行成功 |
| `answer.alive` | Worker 仍在运行 |
| `answer.ready` | `true` 才表示当前可接收新的业务请求 |

也可以通过 HTTP 检查同一个 Worker。以下命令适用于默认的本机无令牌配置。

```sh
curl -sS -X POST http://127.0.0.1:8080/health_check
```

两种调用返回的 `answer.worker_id` 应一致。`flowllm start job=health_check` 会创建新实例，无法验证已有服务。

## 4. 停止服务

在终端 B 执行，释放端口供下一个示例使用。

```sh
flowllm daemon stop
```

已有服务时，可跳过启动步骤，设置 `FLOWLLM_URL` 后直接调用。`daemon` 命令只管理本地工作区，连接远程服务时跳过停止步骤。

下一步 → [开发第一个工具](02-first-tool.md) · [文档首页](../index.md)
