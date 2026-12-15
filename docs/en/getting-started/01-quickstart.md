# Quickstart

[中文](../../zh/getting-started/01-quickstart.md)

Check a running service with the built-in `health_check` tool. You can complete this guide without an LLM or a model API key.

## 1. Install from the repository root

Use Python 3.11+ on Linux or macOS. If you haven’t downloaded the source yet, run `git clone https://github.com/FlowLLM-AI/flowllm.git` and `cd flowllm`. Install FlowLLM and the [FlowApp example](../../flowapp/) together.

```sh
pip install -e . -e ./docs/flowapp
flowllm start job=version
```

The local call succeeds when `success` is `true` and `answer` contains the application version. The command then exits.

- For the framework alone, use `pip install -e .`. Add `-e ./docs/flowapp` for the `flowapp` command. Editable installs pick up changes to the example code.
- If your Python environment requires isolation, create one with `python3 -m venv .venv` and activate it with `source .venv/bin/activate` before installing.

## 2. Start the service

Run this command in terminal A and leave it running.

```sh
flowllm start
```

The default URL is `http://127.0.0.1:8080`. The same service accepts MCP connections at `/mcp`. If you set `FLOWLLM_TOKEN`, configure the client with the same credential. See [Deployment](../operations/01-deployment.md).

## 3. Check the running service

In terminal B, open the same repository directory and use the same Python environment.

```sh
flowllm help
flowllm help name=health_check
flowllm health_check
```

By default you can see `version`, `help`, and `health_check`. Check three fields in the response.

| Field | Meaning |
| --- | --- |
| `success` | `true` means the check succeeded |
| `answer.alive` | The worker is running |
| `answer.ready` | Only `true` means the worker can accept new application requests |

You can also check the same worker over HTTP. This command assumes the default local configuration without a token.

```sh
curl -sS -X POST http://127.0.0.1:8080/health_check
```

Both calls should return the same `answer.worker_id`. The command `flowllm start job=health_check` creates a new instance, so it cannot check an existing service.

## 4. Stop the service

In terminal B, release the port for the next example.

```sh
flowllm daemon stop
```

If you already have a service, skip startup and set `FLOWLLM_URL` to call it. The `daemon` command manages only the local workspace. Skip shutdown when using a remote service.

Next → [Build your first tool](02-first-tool.md) · [Documentation](../index.md)
