# 开发第一个应用

[English](../../en/developers/first-app.md)

[FlowDemo](../../../flowdemo/README_ZH.md) 是一个可以独立安装的 Python 应用。它能查询支持的语言，也能按指定语言问候用户。[安装后](../start/quickstart.md)在终端 A 运行 `flowdemo start`。终端 B 通过默认的 `http://127.0.0.1:8080` 调用两个 Job。

```sh
flowdemo languages
flowdemo greet name=Flow language=zh
```

两次调用的 `answer` 分别是 `["en", "zh"]` 和 `"你好，Flow！"`。

## 开发一个应用的四步

| 步骤 | 修改文件 | 在 FlowDemo 中做什么 |
| --- | --- | --- |
| 1. 写组件 | `greetings.py` | 用 `Greeter` 保存问候语模板，声明后端名 `local` |
| 2. 写 Step | `greetings.py` | 用 `GreetStep` 处理一次请求，声明后端名 `greet_step` |
| 3. 定义应用 | `__init__.py` | 继承 `Application`，选择业务模块和配置文件 |
| 4. 组装 Job | `default.yaml` | 让 `greet` 执行 `greet_step`，传入组件实例 `default` |

## 步骤 1 和 2 · 编写组件和 Step

在 [greetings.py](../../../flowdemo/flowdemo/greetings.py) 中，`Greeter` 保存问候语模板。`GreetStep` 和 `LanguagesStep` 通过 `Ref(Greeter)` 共用这个组件。

```python
from typing import ClassVar, Literal

from pydantic import Field

from flowllm import BaseComponent, BaseStep, Ref, Request, register

__all__ = ["GreetStep", "Greeter", "LanguagesStep"]


@register("local")
class Greeter(BaseComponent):
    component_type = "greeter"
    templates: ClassVar = {"en": "Hello, {name}!", "zh": "你好，{name}！"}

    def greet(self, name: str, language: str = "en") -> str:
        return self.templates[language].format(name=name)


class GreetRequest(Request):
    name: str = Field(default="flowllm", min_length=1)
    language: Literal["en", "zh"] = "en"


@register("greet_step")
class GreetStep(BaseStep):
    input_model = GreetRequest
    output_model = str
    greeter = Ref(Greeter)

    async def execute(self, ctx):
        ctx.response.answer = self.greeter.greet(ctx.request.name, ctx.request.language)


@register("languages_step")
class LanguagesStep(BaseStep):
    output_model = list[str]
    greeter = Ref(Greeter)

    async def execute(self, ctx):
        ctx.response.answer = list(self.greeter.templates)
```

`GreetRequest` 提供默认值，去掉字符串首尾空白，拒绝空姓名和不支持的语言代码。FlowLLM 还用这些字段生成 `help`、MCP 参数说明和 Agent 使用指南。

## 步骤 3 · 定义应用

`@register("local")` 给 `Greeter` 标记后端名。`component_type` 决定组件类别，Step 的类别由基类决定。[应用入口](../../../flowdemo/flowdemo/__init__.py) 通过 `modules` 选择要使用的 Python 模块。

```python
from flowllm import Application, AppSpec, run_cli

from . import greetings
from ._version import __version__

__all__ = ["FlowDemo", "__version__", "main"]


class FlowDemo(Application):
    spec = AppSpec("flowdemo", __version__, "flowdemo:default.yaml", web_assets="flowdemo:static")
    modules = (greetings,)


def main():
    run_cli(FlowDemo)
```

`AppSpec` 指定应用名称、[版本](../../../flowdemo/flowdemo/_version.py)、默认配置。把 `FlowDemo` 定义在模块顶层，方便 Worker 导入。[pyproject.toml](../../../flowdemo/pyproject.toml) 安装 `flowdemo` 命令，并将 YAML 配置打包。

应用组装时，FlowLLM 先加载内置实现，再从 `modules` 指定的模块里选取 `__all__` 导出且带 `@register` 的类。项目拆成两个包时，写 `from . import components, steps` 和 `modules = (components, steps)`，在各自的 `__init__.py` 中导出实现。新增 Step 只需在对应包中实现并导出，再在 YAML 里引用它。

## 步骤 4 · 用 YAML 组装 Job

[default.yaml](../../../flowdemo/flowdemo/default.yaml) 创建一个名为 `default` 的 `greeter` 实例。两个 Job 分别选择自己的 Step，并传入同一个实例。

```yaml
skill:
  examples:
    greet: {name: Flow}

# Both jobs use the same local Greeter instance named default.
components:
  greeter:
    default: {backend: local}

service:
  web:
    role: viewer

access:
  roles:
    public:
      jobs: {version: {}, help: {}, health_check: {}, build_skill: {}, greet: {}, languages: {}}
    viewer:
      jobs: {greet: {}, languages: {}}

jobs:
  version: {exposure: http}
  help: {exposure: http}
  health_check: {exposure: http}
  build_skill: {exposure: http}
  greet:
    description: Greet a person by name in English or Chinese.
    description_zh: 按姓名用中文或英文问候用户。
    exposure: tool
    effect: read
    steps: [{backend: greet_step, refs: {greeter: default}}]
  languages:
    description: List the language codes accepted by greet.
    description_zh: 列出 greet 支持的语言代码。
    exposure: tool
    effect: read
    steps: [{backend: languages_step, refs: {greeter: default}}]
```

`exposure: tool` 允许 JSON Job 通过 HTTP 和 MCP 发布。服务未配置令牌时，本机匿名用户可以访问 `access.roles.public.jobs` 中的公开 Job。`refs` 按名称选择共享组件。

## 运行应用

修改代码或配置后，先运行 `flowdemo daemon stop`，再在终端 A 执行 `flowdemo start`。终端 B 验证参数和调用结果。若[启用了鉴权](../guide/deployment.md)，先在终端 B 设置 `FLOWLLM_TOKEN`。

```sh
flowdemo help name=greet
flowdemo greet name=Flow
curl --json '{"name":"Flow"}' "${FLOWLLM_URL:-http://127.0.0.1:8080}/jobs/greet"
```

启用鉴权时，给 `curl` 加上 `-H "Authorization: Bearer $FLOWLLM_TOKEN"`。两次问候都返回 `Hello, Flow!`。还可以试试 [MCP 和 Python SDK](../reference/interfaces.md)，结束后执行 `flowdemo daemon stop`。

## 用 FlowDemo 创建自己的应用

在已安装 FlowLLM 的环境中，先让自己的命令跑起来，再替换业务代码。

1. 新建项目目录 `myapp/`，把 [FlowDemo](../../../flowdemo/) 的 `pyproject.toml`、`README.md` 和内层 `flowdemo/` 包复制进去。把内层包改名为 `myapp/`。
2. 在 `pyproject.toml` 和 `myapp/__init__.py` 中将 `flowdemo` 全部替换为 `myapp`，把类名 `FlowDemo` 改为 `MyApp`。这样 CLI 入口是 `myapp:main`，配置路径是 `myapp:default.yaml`。
3. 在含有 `pyproject.toml` 的新项目目录中运行以下命令。

```sh
pip install -e .
myapp start
```

在终端 B 进入同一个 `myapp/` 项目目录，验证新应用并停服。

```sh
myapp greet name=Flow language=zh
myapp daemon stop
```

看到 `你好，Flow！` 后，就可以在 `myapp/greetings.py` 里写自己的组件和 Step，在 `myapp/default.yaml` 里组装 Job。

下一步 → [生成 Skill](../guide/skill.md) · [文档首页](../index.md)
