# 开发第一个工具

[English](../../en/getting-started/02-first-tool.md)

做一个接收名字、返回问候语的工具。先按[快速开始](01-quickstart.md)安装，再运行仓库里的 [FlowApp](../../flowapp/)。

```sh
flowapp start job=demo name=Flow
flowapp start job=demo
```

第一条返回 `Hello, Flow!`，第二条没有传名字，返回 `Hello, flowllm!`。

| 文件 | 负责什么 |
| --- | --- |
| [flowapp/__init__.py](../../flowapp/flowapp/__init__.py) | 写问候逻辑，注册 Step 和应用入口 |
| [flowapp/_version.py](../../flowapp/flowapp/_version.py) | 示例应用的版本来源，打包和 `AppSpec` 共用 |
| [flowapp/default.yaml](../../flowapp/flowapp/default.yaml) | 声明输入参数，选择开放的入口 |
| [pyproject.toml](../../flowapp/pyproject.toml) | 安装 `flowapp` 命令，打包 YAML |
| [flowapp/skill/zh.yaml](../../flowapp/flowapp/skill/zh.yaml) | 为中文 Skill 提供问候示例与工具说明 |

## 1. 写一个 Step

每次调用工具，框架都会执行一次 `execute()`。从 `self.context.arguments` 读取参数，把结果写入 `self.context.response.answer`。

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

`AppSpec` 指定应用名、版本、包内配置和注册函数。把 `FlowApp` 放在模块顶层，方便服务进程导入。[示例源码](../../flowapp/flowapp/__init__.py)还指定了中文 Skill 资源，下一节会介绍。

## 2. 把 Step 开放为工具

在 `flowapp/default.yaml` 中声明 `name` 是可选字符串。传入时至少要有一个字符。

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

`demo_step` 是注册名，`demo` 是调用时的工具名。`enable_serve` 打开远程调用，`service.mcp.jobs` 把 MCP 工具列表限制为 `demo`。

框架用 `parameters` 校验请求，并生成 `help`、MCP 和 `SKILL.md` 的参数说明。想用 Python 声明参数时，单个 Step 也可以改用 [input_model](../guides/01-steps.md)。两种方式选一种即可。

若从空目录搭建，沿用示例的 [pyproject.toml](../../flowapp/pyproject.toml)，将上面的两个文件和 [`_version.py`](../../flowapp/flowapp/_version.py) 放入其同级的 `flowapp/` 子目录，在项目根目录运行 `pip install -e .`。开发当前分支时需先安装匹配的 FlowLLM 源码。

## 3. 启动并验证

先停止占用 8080 端口的旧示例。在终端 A 执行 `flowapp start`，在终端 B 使用同一个环境。

```sh
flowapp help name=demo
flowapp demo name=Flow
curl --json '{"name":"Flow"}' http://127.0.0.1:8080/demo
```

两次问候的 `answer` 都应为 `Hello, Flow!`。试试 `flowapp demo typo=Flow`，未声明的参数会触发 `invalid_request`。对照[四种入口](../reference/01-api.md)可用 MCP 和 Python 调用同一个 Job。

## 4. 改成自己的工具（可选）

把 `DemoStep.execute()` 中的问候语改为 `f"你好，{name}！"`，再运行 `flowapp start job=demo name=Flow`。本地调用会立即使用新代码。若服务已经启动，先用 `flowapp daemon stop` 停止原实例，再运行 `flowapp start` 重新加载。继续下一节前，用 `flowapp daemon stop` 停止服务并还原问候语。后续示例使用原始代码和 8080 端口。

下一步 → [自动生成 Skill](03-skill.md) · [文档首页](../index.md)
