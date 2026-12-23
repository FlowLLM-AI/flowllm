# 插件开发

[English](../../en/developers/plugins.md)

[FlowDemo](../../../flowdemo/flowdemo/greetings.py) 通过 `@register(...)` 注册自己的 Step。多个应用需要共用一组 Step 时，可以把它们打包成插件，由各个应用按需启用。

## 1. 创建插件包

```text
ping-plugin/
├── pyproject.toml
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
version = "0.1.0"
requires-python = ">=3.11"
dependencies = ["flowllm"]

[project.entry-points."flowllm.plugins"]
ping = "ping_plugin"

[tool.setuptools.package-data]
ping_plugin = ["plugin.yaml"]
```

在 `ping_plugin/__init__.py` 实现 Step。

```python
from flowllm import BaseStep

class PingStep(BaseStep):
    async def execute(self, ctx):
        ctx.response.answer = "pong"
```

插件在 `ping_plugin/plugin.yaml` 中声明后端和默认配置。插件管理器按清单读取类，因此这里无需再写 `@register`。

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

## 2. 安装、检查和启用

在安装 FlowLLM 的环境中进入 `ping-plugin/`。用普通安装将 `plugin.yaml` 放入模块目录。

```sh
pip install .
```

```sh
flowllm plugins list
flowllm plugins inspect ping
```

终端 A 启动服务并启用插件。

```sh
flowllm start 'plugins=["ping"]' 'access.roles.public.jobs={"ping":{},"health_check":{}}'
```

终端 B 进入同一 `ping-plugin/` 目录，连接默认的 `http://127.0.0.1:8080`。若服务开启了鉴权，先设置 `FLOWLLM_TOKEN`。验证后停服。

```sh
flowllm health_check
flowllm ping
flowllm daemon stop
```

已启用时 `ping` 返回 `pong`。未启用时返回 `not_found`。

## 3. 扩展和发布

| 字段 | 规则 |
| --- | --- |
| `api_version`、`requires` | 当前清单版本为 `1`，依赖按安装环境中的发行包版本检查 |
| `backends` | 按 `step`、`job` 或组件类型分组。类路径必须在入口模块或其子模块中。类别须与基类或组件的 `component_type` 一致。 |
| `tasks` | 任务类型名映射到 `模块:类名`，类继承 `BaseTask` |
| `application_defaults` | 只能声明 `jobs` 和 `components`。后端、Job 和同类组件实例要避免重名 |

已安装插件用 `plugins list` 检查，当前应用已启用的插件用 `manage_plugins` 检查。启用会导入 Python 代码，只加载可信包。

发布前用 `python -m build` 构建，检查 wheel 是否包含 `plugin.yaml`，在干净环境安装并重复上述验证。

[插件加载源码](../../../flowllm/plugin/manager.py) · [文档首页](../index.md)
