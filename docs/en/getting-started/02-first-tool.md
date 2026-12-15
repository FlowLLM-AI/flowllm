# Build your first tool

[中文](../../zh/getting-started/02-first-tool.md)

[Install FlowApp](01-quickstart.md) and run `demo` locally.

```sh
flowapp start job=demo name=Flow
flowapp start job=demo
```

`name=Flow` returns `Hello, Flow!`. Omitting `name` returns `Hello, flowllm!`.

| File | Purpose |
| --- | --- |
| [flowapp/__init__.py](../../flowapp/flowapp/__init__.py) | Define the greeting, register the step, and expose the application entry point |
| [flowapp/_version.py](../../flowapp/flowapp/_version.py) | The example package and its `AppSpec` read the same version |
| [flowapp/default.yaml](../../flowapp/flowapp/default.yaml) | Declare input parameters and select the interfaces to expose |
| [pyproject.toml](../../flowapp/pyproject.toml) | Install the `flowapp` command and package the YAML files |
| [flowapp/skill/zh.yaml](../../flowapp/flowapp/skill/zh.yaml) | Provide the Chinese greeting example and tool description for the skill |

## 1. Write a step

Read inputs from `self.context.arguments` and write the result to `self.context.response.answer`.

```python
from flowllm import Application, AppSpec, BaseStep, run_cli

from ._version import __version__

class DemoStep(BaseStep):
    async def execute(self):
        name = self.context.arguments.get("name", "flowllm")
        self.context.response.answer = f"Hello, {name}!"

def register(registry):
    registry.register("step", "demo_step", DemoStep)

class FlowApp(Application):
    spec = AppSpec("flowapp", __version__, "flowapp:default.yaml", register)

def main():
    run_cli(FlowApp)
```

Define `FlowApp` at module level so worker processes can import it. The [source](../../flowapp/flowapp/__init__.py) also registers the Chinese skill template.

## 2. Expose the step as a tool

In `flowapp/default.yaml`, declare `name` as an optional string. If supplied, it must contain at least one character.

```yaml
service:
  mcp:
    jobs: [demo]

jobs:
  demo:
    description: Greet a person by name.
    enable_serve: true
    parameters:
      properties:
        name: {type: string, minLength: 1}
    steps: [{backend: demo_step}]
```

`demo_step` is the registered step name. Clients call the tool by its job name, `demo`. The `enable_serve` flag allows remote calls and `service.mcp.jobs` limits the MCP tool list to `demo`.

FlowLLM uses `parameters` to validate requests and describe inputs in `help`, MCP, and `SKILL.md`. For a single step, you can instead declare inputs in Python with [input_model](../guides/01-steps.md). Choose one source for the schema.

## 3. Start and verify

With port 8080 free, run `flowapp start` in terminal A. In terminal B, use the same Python environment.

```sh
flowapp help name=demo
flowapp demo name=Flow
curl --json '{"name":"Flow"}' http://127.0.0.1:8080/demo
```

The CLI and HTTP calls return `Hello, Flow!`. [MCP and Python examples](../reference/01-api.md)

### Undeclared argument

```sh
flowapp demo typo=Flow
```

```json
{
  "success": false,
  "answer": null,
  "metadata": {
    "job": "demo",
    "worker_id": "fe55183fd96f4ac09551cf09edfb43c4",
    "execution_id": "fb370ddb1002487da441e43da425ef80",
    "request_id": "91e5f88191bd41449d09240c5b26a0ba",
    "phase": "call",
    "error": {
      "code": "invalid_request",
      "message": "demo",
      "retryable": false
    },
    "duration_ms": 0.19
  }
}
```

## 4. Customize the greeting (optional)

Stop the service with `flowapp daemon stop`. Change the greeting in `DemoStep.execute()` to `f"你好，{name}！"` and rerun `flowapp start job=demo name=Flow`. Restore the original greeting before the next guide.

Next → [Generate an agent skill](03-skill.md) · [Documentation](../index.md)
