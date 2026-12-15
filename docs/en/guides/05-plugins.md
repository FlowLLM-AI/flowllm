# Develop plugins

[中文](../../zh/guides/05-plugins.md)

Use `AppSpec.register` for steps specific to one application. To share functionality across applications, publish a Python package that each app can enable by name. This example provides a `ping` tool that returns `pong`.

## 1. Create the package

Create the four files below. Write the plugin’s own three-part version on one line in `VERSION`.

```text
ping-plugin/
├── pyproject.toml
├── VERSION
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
dynamic = ["version"]
requires-python = ">=3.11"
dependencies = ["flowllm"]

[project.entry-points."flowllm.plugins"]
ping = "ping_plugin"

[tool.setuptools.dynamic]
version = {file = "VERSION"}

[tool.setuptools.package-data]
ping_plugin = ["plugin.yaml"]
```

Implement the step in `ping_plugin/__init__.py`.

```python
from flowllm import BaseStep


class PingStep(BaseStep):
    async def execute(self):
        self.context.response.answer = "pong"
```

Register the backend and supply defaults in `ping_plugin/plugin.yaml`.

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
      enable_serve: true
      steps: [{backend: ping_step}]
```

## 2. Install, inspect, and enable

Use a Python environment with the current FlowLLM installed. From `ping-plugin/`, perform a regular installation so the manifest lands in the installed module directory.

```sh
pip install .
flowllm plugins list
flowllm plugins inspect ping
flowllm start job=ping 'plugins=["ping"]'
```

The final command should return `answer` set to `pong`. Omit `plugins` to see `not_found`. To expose the tool through a service, run `flowllm start 'plugins=["ping"]'`. Use `flowllm ping` in another terminal, then `flowllm daemon stop` to finish.

## 3. Extend and publish

| Field | Rule |
| --- | --- |
| `api_version`, `requires` | The current manifest version is `1`. Dependency checks use installed distribution versions. |
| `backends` | Group entries by `step`, `job`, or component type. Classes must live in the entry module or its submodules. |
| `tasks` | Map task type names to `module:ClassName`. Classes must subclass `BaseTask`. |
| `application_defaults` | Only `jobs` and `components` are allowed. Choose unique names for backends, jobs, and component instances of the same type. |

Use `plugins list` to inspect installed plugins and `manage_plugins` to see those enabled for the current app. Enabling a plugin imports Python code. Load only trusted packages.

Before publishing, run `python -m build` and install the wheel in a clean environment. Repeat the checks above and verify that it contains `plugin.yaml`. Distribute the wheel through your team’s package release process.

[Plugin loader source](../../../flowllm/plugin/manager.py) · [Documentation](../index.md)
