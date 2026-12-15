# 快速开始

[English](../../en/getting-started/01-quickstart.md)

## 1. 安装 FlowLLM 和 FlowApp

支持 Linux 和 macOS，需 Python 3.11+。

```sh
git clone https://github.com/FlowLLM-AI/flowllm.git
cd flowllm
pip install -e . -e ./docs/flowapp
```

只装框架用 `pip install -e .`，后续工具教程还需要 [FlowApp 示例](../../flowapp/)。

## 2. 在终端 A 启动服务

```sh
flowllm start
```

HTTP 和 MCP 共用 `http://127.0.0.1:8080`，MCP 路径为 `/mcp`。令牌配置见[部署指南](../operations/01-deployment.md)。

## 3. 在终端 B 检查服务状态

```sh
flowllm health_check
```

```json
{
  "success": true,
  "answer": {
    "alive": true,
    "ready": true,
    "worker_id": "03e1129d1bb346a4bc74abd79bebe853"
  },
  "metadata": {
    "job": "health_check",
    "worker_id": "03e1129d1bb346a4bc74abd79bebe853",
    "execution_id": "edea7ddac0c44d4fbd756054c77d1318",
    "request_id": "ccc87658d9754acbaf462c3fc44ae58b",
    "phase": "call",
    "duration_ms": 0.081
  }
}
```

`alive` 表示 Worker 在运行，`ready` 表示可以接收业务请求。

### 通过 HTTP 检查（默认本机配置）

```sh
curl -sS -X POST http://127.0.0.1:8080/health_check
```

CLI 与 HTTP 返回的 `answer.worker_id` 应一致。`flowllm start job=health_check` 检查的是新实例。

## 4. 停止服务

在启动服务的目录执行。

```sh
flowllm daemon stop
```

`FLOWLLM_URL` 指定 CLI 调用的远程服务。`daemon stop` 只管理本地工作区。

下一步 → [开发第一个工具](02-first-tool.md) · [文档首页](../index.md)
