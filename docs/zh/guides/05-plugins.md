# 插件开发

[English](../../en/guides/05-plugins.md)

只在一个应用使用的 Step 直接通过 `AppSpec.register` 注册即可。多个应用需要共享同一套能力时，可以发布独立 Python 包，让各应用按名称启用。下面的示例插件提供 `ping`，返回 `pong`。

## 1. 创建插件包

在空目录下创建四个文件。在 `VERSION` 中写一行插件自己的三段式版本号。

```text
ping-plugin/
├── pyproject.toml
├── VERSION
└── ping_plugin/
    ├── __init__.py
    └── plugin.yaml
```

`pyproject.toml` 通过 `flowllm.plugins` 入口声明插件名和模块，并把清单放入安装包。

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

在 `ping_plugin/__init__.py` 实现 Step。

```python
from flowllm import BaseStep


class PingStep(BaseStep):
    async def execute(self):
        self.context.response.answer = "pong"
```

用 `ping_plugin/plugin.yaml` 注册后端并提供默认配置。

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

## 2. 安装、检查和启用

在装有当前 FlowLLM 的 Python 环境中，进入 `ping-plugin/` 执行普通安装，确保清单位于已安装的模块目录。

```sh
pip install .
flowllm plugins list
flowllm plugins inspect ping
flowllm start job=ping 'plugins=["ping"]'
```

最后一条命令的 `answer` 应为 `pong`。省略 `plugins` 再调用会得到 `not_found`。要通过服务提供工具，运行 `flowllm start 'plugins=["ping"]'`。在另一个终端用 `flowllm ping` 调用，结束时执行 `flowllm daemon stop`。

## 3. 扩展和发布

| 字段 | 规则 |
| --- | --- |
| `api_version`、`requires` | 当前清单版本为 `1`，依赖按安装环境中的发行包版本检查 |
| `backends` | 按 `step`、`job` 或组件类型分组。类路径必须在入口模块或其子模块中 |
| `tasks` | 任务类型名映射到 `模块:类名`，类继承 `BaseTask` |
| `application_defaults` | 只能声明 `jobs` 和 `components`。后端、Job 和同类组件实例要避免重名 |

已安装插件用 `plugins list` 检查，当前应用已启用的插件用 `manage_plugins` 检查。启用会导入 Python 代码，只加载可信包。

发布前运行 `python -m build`，在干净环境中安装构建出的 wheel，重复上面的检查，确认包含 `plugin.yaml`。按团队的包发布流程分发 wheel。

[插件加载源码](../../../flowllm/plugin/manager.py) · [文档首页](../index.md)
