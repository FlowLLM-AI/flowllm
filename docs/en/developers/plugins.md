# Develop plugins

[中文](../../zh/developers/plugins.md)

[FlowDemo](../../../flowdemo/flowdemo/greetings.py) registers its own steps with `@register(...)`. To share steps across applications, package them as a plugin. Each application chooses which plugins to load.

## 1. Create the package

```text
ping-plugin/
├── pyproject.toml
└── ping_plugin/
    ├── __init__.py
    └── plugin.yaml
```

In `pyproject.toml`, use the `flowllm.plugins` entry point to declare the plugin name and module. Include the manifest in the distribution.

```toml
[build-system]
requires = ["setuptools>=77"]
build-backend = "setuptools.build_meta"

[project]
name = "flowllm-ping-example"
version = "0.1.0"
requires-python = ">=3.11"
dependencies = ["flowllm"]

[project.entry-points."flowllm.plugins"]
ping = "ping_plugin"

[tool.setuptools.package-data]
ping_plugin = ["plugin.yaml"]
```

Implement the step in `ping_plugin/__init__.py`.

```python
from flowllm import BaseStep

class PingStep(BaseStep):
    async def execute(self, ctx):
        ctx.response.answer = "pong"
```

Declare the backend and defaults in `ping_plugin/plugin.yaml`. The plugin manager loads the class from this manifest, so it needs no `@register` decorator.

```yaml
api_version: 1
requires: ["flowllm"]
backends:
  step:
    ping_step: ping_plugin:PingStep
application_defaults:
  jobs:
    ping:
      description: Return pong.
      exposure: tool
      steps: [{backend: ping_step}]
```

## 2. Install, inspect, and enable

Install from `ping-plugin/` in the same environment as FlowLLM. A regular install places `plugin.yaml` alongside the module.

```sh
pip install .
```

```sh
flowllm plugins list
flowllm plugins inspect ping
```

Start the service with the plugin enabled in terminal A.

```sh
flowllm start 'plugins=["ping"]' 'access.roles.public.jobs={"ping":{},"health_check":{}}'
```

In terminal B, enter the same `ping-plugin/` directory and check the default service at `http://127.0.0.1:8080`. Set `FLOWLLM_TOKEN` if the service requires it. Stop the service when finished.

```sh
flowllm health_check
flowllm ping
flowllm daemon stop
```

Expect `pong` when enabled and `not_found` otherwise.

## 3. Extend and publish

| Field | Rule |
| --- | --- |
| `api_version`, `requires` | The current manifest version is `1`. Dependency checks use installed distribution versions. |
| `backends` | Group entries by `step`, `job`, or component type. Classes must live in the entry module or its submodules. Match the type to the base class or the component’s `component_type`. |
| `tasks` | Map task type names to `module:ClassName`. Classes must subclass `BaseTask`. |
| `application_defaults` | Only `jobs` and `components` are allowed. Choose unique names for backends, jobs, and component instances of the same type. |

Use `plugins list` to inspect installed plugins and `manage_plugins` to see those enabled for the current app. Enabling a plugin imports Python code. Load only trusted packages.

Build with `python -m build`, install the wheel in a clean environment and repeat the checks above. Verify that the wheel contains `plugin.yaml`.

[Plugin loader source](../../../flowllm/plugin/manager.py) · [Documentation](../index.md)
