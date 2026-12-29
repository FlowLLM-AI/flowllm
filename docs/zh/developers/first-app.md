# 开发第一个应用

[English](../../en/developers/first-app.md)

以 [FlowDemo](../../../examples/) 为例。[安装](../start/quickstart.md#从源码安装并体验-flowdemo)后先跑通问候，再沿着下面几个文件构建自己的应用。

## 定义输入和行为

在 [schema/greet.py](../../../examples/flowdemo/plugins/greeting/schema/greet.py) 定义一次输入。校验、CLI 帮助和 MCP 工具发现共用这些字段。

```python
"""Validate the greeting inputs."""

from typing import Literal

from pydantic import Field

from flowllm import Request


class GreetRequest(Request):
    name: str = Field(default="flowllm", min_length=1)
    language: Literal["en", "zh"] = "en"
```

每次请求都创建新的 [Step](../../../examples/flowdemo/plugins/greeting/steps/greetings.py)。两个 Step 依赖 [BaseGreeter](../../../examples/flowdemo/plugins/greeting/components/greeter/base.py) 接口，共用一个 [LocalGreeter](../../../examples/flowdemo/plugins/greeting/components/greeter/local.py) 实例。

```python
"""List the available languages and greet a person."""

from flowllm import BaseStep, JobContext, Ref, register

from ..components.greeter import BaseGreeter
from ..schema import GreetRequest


@register("greet_step")
class GreetStep(BaseStep):
    input_model = GreetRequest
    greeter = Ref(BaseGreeter)

    async def execute(self, ctx: JobContext[GreetRequest]) -> str:
        return self.greeter.greet(ctx.request.name, ctx.request.language)


@register("languages_step")
class LanguagesStep(BaseStep):
    greeter = Ref(BaseGreeter)

    async def execute(self, ctx: JobContext) -> list[str]:
        return self.greeter.languages()
```

## 声明应用

[FlowDemo](../../../examples/flowdemo/core/application.py) 直接继承 [FlowLLMApp](../../../flowllm/core/application.py)。命令行入口指向 `flowdemo:FlowDemo.cli`。

- `app_name` 决定工作目录、环境变量前缀和插件入口组。省略 `logo` 时，启动横幅显示应用名。
- `defaults` 指向应用的默认配置。FlowLLM 默认启用 Machine，FlowDemo 默认提供问候功能。子类声明 `app_name` 并省略 `defaults` 时只使用框架默认配置。扩展同一个应用时，省略 `app_name` 就能沿用父类配置。
- `web_assets` 指向可选 Web 服务的静态资源。

```python
"""A bilingual greeting application built with FlowLLM."""

from flowllm import FlowLLMApp

from .._version import __version__


class FlowDemo(FlowLLMApp):
    app_name = "flowdemo"
    version = __version__
    logo = "FlowDemo"
    defaults = "flowdemo:builtin/config/default.yaml"
    web_assets = "flowdemo:static"
```

## 配置任务

[应用默认配置](../../../examples/flowdemo/builtin/config/default.yaml)选择问候插件。

```yaml
plugins:
  - greeting
```

[插件清单](../../../examples/flowdemo/plugins/greeting/plugin.yaml)列出定义实现的模块，选择 `local` 后端并组装两个任务。`Ref(BaseGreeter)` 取名为 `default` 的实例。

```yaml
backends:
  - components.greeter.local
  - steps.greetings

defaults:
  components:
    greeter:
      default:
        backend: local

  jobs:
    greet:
      description: Greet a person by name in English or Chinese.
      description_zh: 按姓名用中文或英文问候用户。
      steps:
        - backend: greet_step
    languages:
      description: List the language codes accepted by greet.
      description_zh: 列出 greet 支持的语言代码。
      steps:
        - backend: languages_step
```

内部任务使用 `expose: false`。公开任务的 CLI、HTTP 和 MCP 调用共用一份输入模型。

## 运行应用

修改代码或配置后，先运行 `flowdemo daemon stop`，再在终端 A 执行 `flowdemo start`。终端 B 验证参数和调用结果。若[启用了鉴权](../guide/deployment.md)，先在终端 B 设置 `FLOWDEMO_TOKEN`。

```sh
flowdemo help name=greet
flowdemo greet name=Flow
curl --json '{"name":"Flow"}' "${FLOWDEMO_URL:-http://127.0.0.1:8080}/jobs/greet"
```

启用鉴权时，给 `curl` 加上 `-H "Authorization: Bearer $FLOWDEMO_TOKEN"`。两次问候都返回 `Hello, Flow!`。还可以试试 [MCP 和 Python SDK](../reference/interfaces.md)，结束后执行 `flowdemo daemon stop`。

## 用 FlowDemo 创建自己的应用

新应用直接依赖 `flowllm`。

1. 新建项目目录 `myapp/`，把 [FlowDemo](../../../examples/) 的 `pyproject.toml`、`README.md` 和内层 `flowdemo/` 包复制进去。把内层包改名为 `myapp/`。
2. 删除 `flowllm.plugins` 入口组，避免向 FlowLLM 重复注册 News。只需要问候时，再删除 `myapp/plugins/news/`、应用入口组的 `news` 行和 News 的包资源声明，保留 `greeting`。
3. 在 `pyproject.toml`、`myapp/core/application.py`、`myapp/core/__init__.py`、`myapp/__init__.py` 中将 `flowdemo` 改为 `myapp`，`FlowDemo` 改为 `MyApp`。检查两个初始化文件的导入和 `__all__`。更新 `myapp/_version.py` 和 `myapp/static/index.html` 的标题。应用名决定 `MYAPP_TOKEN`、`MYAPP_URL` 和 `myapp.plugins` 入口组。
4. 在含有 `pyproject.toml` 的新项目目录中运行以下命令。

```sh
pip install -e .
myapp config check
myapp start
```

在终端 B 进入同一个 `myapp/` 项目目录，验证新应用并停服。

```sh
myapp greet name=Flow language=zh
myapp daemon stop
```

在 `myapp/plugins/greeting/` 下分别修改 `components/`、`schema/` 和 `steps/`，在同一目录的 `plugin.yaml` 中组装任务。

下一步 → [编写 Skill](../guide/skill.md)
