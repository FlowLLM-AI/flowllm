# 开发第一个应用

[English](../../en/getting-started/02-first-app.md)

[FlowDemo](../../../flowdemo/README_ZH.md) 是一个可以独立安装的 Python 应用。它能查询支持的语言，也能按指定语言问候用户。[安装后](01-quickstart.md)可以分别运行这两个 Job。

```sh
flowdemo start job=languages
flowdemo start job=greet name=Flow language=zh
```

两次调用的 `answer` 分别是 `["en", "zh"]` 和 `"你好，Flow！"`。

## 1. 编写业务逻辑

在 [greetings.py](../../../flowdemo/flowdemo/greetings.py) 中，`Greeter` 保存问候语模板。`GreetStep` 和 `LanguagesStep` 通过 `Ref(Greeter)` 共用这个组件。

```python
from typing import ClassVar, Literal

from pydantic import Field

from flowllm import BaseComponent, BaseStep, Ref, Request


class Greeter(BaseComponent):
    component_type = "greeter"
    templates: ClassVar = {"en": "Hello, {name}!", "zh": "你好，{name}！"}

    def greet(self, name: str, language: str = "en") -> str:
        return self.templates[language].format(name=name)


class GreetRequest(Request):
    name: str = Field(default="flowllm", min_length=1)
    language: Literal["en", "zh"] = "en"


class GreetStep(BaseStep):
    input_model = GreetRequest
    greeter = Ref(Greeter)

    async def execute(self):
        ctx = self.context
        ctx.response.answer = self.greeter.greet(ctx.request.name, ctx.request.language)


class LanguagesStep(BaseStep):
    greeter = Ref(Greeter)

    async def execute(self):
        self.context.response.answer = list(self.greeter.templates)
```

`GreetRequest` 提供默认值，去掉字符串首尾空白，拒绝空姓名和不支持的语言代码。FlowLLM 还用这些字段生成 `help`、MCP 参数说明和 Agent 使用指南。

## 2. 注册应用

[`__init__.py`](../../../flowdemo/flowdemo/__init__.py) 将 Python 类注册为配置文件能引用的名称。

```python
from flowllm import Application, AppSpec, run_cli

from ._version import __version__
from .greetings import Greeter, GreetStep, LanguagesStep

__all__ = ["FlowDemo", "__version__", "main"]


def register(registry):
    registry.register("greeter", "local", Greeter)
    registry.register("step", "greet_step", GreetStep)
    registry.register("step", "languages_step", LanguagesStep)


class FlowDemo(Application):
    spec = AppSpec("flowdemo", __version__, "flowdemo:default.yaml", register)


def main():
    run_cli(FlowDemo)
```

`AppSpec` 指定应用名称、[版本](../../../flowdemo/flowdemo/_version.py)、默认配置和注册函数。把 `FlowDemo` 定义在模块顶层，方便 Worker 导入。[pyproject.toml](../../../flowdemo/pyproject.toml) 安装 `flowdemo` 命令，并将 YAML 配置打包。

## 3. 发布两个 Job

[default.yaml](../../../flowdemo/flowdemo/default.yaml) 创建一个名为 `default` 的 `greeter` 实例。两个 Job 分别选择自己的 Step，并传入同一个实例。

```yaml
skill:
  examples:
    greet: {name: Flow}

components:
  greeter:
    default: {backend: local}

service:
  mcp:
    jobs: [greet, languages]

jobs:
  greet:
    description: Greet a person by name in English or Chinese.
    description_zh: 按姓名用中文或英文问候用户。
    enable_serve: true
    steps: [{backend: greet_step, greeter: default}]
  languages:
    description: List the language codes accepted by greet.
    description_zh: 列出 greet 支持的语言代码。
    enable_serve: true
    steps: [{backend: languages_step, greeter: default}]
```

`enable_serve` 允许通过 HTTP 和远程 CLI 调用 Job。`service.mcp.jobs` 选择哪些 Job 对外提供 MCP 工具。`skill.examples` 为自动生成的使用指南提供示例参数。

## 4. 运行应用

在一个终端执行 `flowdemo start`，在另一个终端调用应用。

```sh
flowdemo help name=greet
flowdemo greet name=Flow
curl --json '{"name":"Flow"}' http://127.0.0.1:8080/greet
```

两次问候都返回 `Hello, Flow!`。还可以试试 [MCP 和 Python SDK](../reference/01-api.md)，结束后执行 `flowdemo daemon stop`。

下一步 → [生成 Skill](03-skill.md) · [文档首页](../index.md)
