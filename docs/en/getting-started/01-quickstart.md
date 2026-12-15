# Quickstart

[中文](../../zh/getting-started/01-quickstart.md)

## 1. Install FlowLLM and FlowApp

Python 3.11+ on Linux or macOS.

```sh
git clone https://github.com/FlowLLM-AI/flowllm.git
cd flowllm
pip install -e . -e ./docs/flowapp
```

For FlowLLM without the [FlowApp example](../../flowapp/), use `pip install -e .`.

## 2. Start the service in terminal A

```sh
flowllm start
```

HTTP and MCP share `http://127.0.0.1:8080`. The MCP path is `/mcp`. For token authentication, see [Deployment](../operations/01-deployment.md).

## 3. Check readiness in terminal B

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

`alive` means the worker is running. Wait for `ready` before sending requests.

### HTTP (local defaults)

```sh
curl -sS -X POST http://127.0.0.1:8080/health_check
```

The CLI and HTTP responses should have the same `answer.worker_id`. `flowllm start job=health_check` checks a new instance.

## 4. Stop the service

Run from the directory where you started the service.

```sh
flowllm daemon stop
```

`FLOWLLM_URL` selects the remote service for CLI calls. `daemon stop` always targets the local workspace.

Next → [Build your first tool](02-first-tool.md) · [Documentation](../index.md)
