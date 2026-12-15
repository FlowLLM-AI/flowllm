# Build your first tool

[中文](../../zh/getting-started/02-first-tool.md)

Build a tool that takes a name and returns a greeting. Follow the [quickstart](01-quickstart.md) to install the packages, then run [FlowApp](../../flowapp/) from the repository.

```sh
flowapp start job=demo name=Flow
flowapp start job=demo
```

The first command returns `Hello, Flow!`. The second omits the name and returns `Hello, flowllm!`.

| File | Purpose |
| --- | --- |
| [flowapp/__init__.py](../../flowapp/flowapp/__init__.py) | Define the greeting, register the step, and expose the application entry point |
| [flowapp/_version.py](../../flowapp/flowapp/_version.py) | The example package and its `AppSpec` read the same version |
| [flowapp/default.yaml](../../flowapp/flowapp/default.yaml) | Declare input parameters and select the interfaces to expose |
| [pyproject.toml](../../flowapp/pyproject.toml) | Install the `flowapp` command and package the YAML files |
| [flowapp/skill/zh.yaml](../../flowapp/flowapp/skill/zh.yaml) | Provide the Chinese greeting example and tool description for the skill |

## 1. Write a step

FlowLLM runs `execute()` once per call. Read the arguments from `self.context.arguments` and write the result to `self.context.response.answer`.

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

`AppSpec` specifies the application name, version, packaged configuration, and registration function. Define `FlowApp` at module level so the service process can import it. The [example source](../../flowapp/flowapp/__init__.py) also specifies the Chinese skill resource covered in the next guide.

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

Starting in an empty directory? Copy the example’s [pyproject.toml](../../flowapp/pyproject.toml), put the two files above and [`_version.py`](../../flowapp/flowapp/_version.py) in a `flowapp/` subdirectory beside it, and run `pip install -e .` at the project root. When developing against this branch, install the matching FlowLLM checkout first.

## 3. Start and verify

Stop any previous example using port 8080. Run `flowapp start` in terminal A and use the same environment in terminal B.

```sh
flowapp help name=demo
flowapp demo name=Flow
curl --json '{"name":"Flow"}' http://127.0.0.1:8080/demo
```

Both calls should return `answer` set to `Hello, Flow!`. Try `flowapp demo typo=Flow` to see how an undeclared argument triggers `invalid_request`. See [Interfaces](../reference/01-api.md) to call the same job via MCP and Python.

## 4. Customize the greeting (optional)

Change the greeting in `DemoStep.execute()` to `f"你好，{name}！"` and run `flowapp start job=demo name=Flow`. Local calls pick up the edit immediately. For a running service, use `flowapp daemon stop` followed by `flowapp start` to reload the code. Before continuing, stop the service with `flowapp daemon stop` and restore the example greeting. The next guides use the original code and port 8080.

Next → [Generate an agent skill](03-skill.md) · [Documentation](../index.md)
