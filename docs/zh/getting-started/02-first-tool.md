# 开发第一个工具

[English](../../en/getting-started/02-first-tool.md)

[安装 FlowApp](01-quickstart.md) 后，在本地运行 `demo`。

```sh
flowapp start job=demo name=Flow
flowapp start job=demo
```

传入 `name=Flow` 得到 `Hello, Flow!`，省略 `name` 得到 `Hello, flowllm!`。

| 文件 | 负责什么 |
| --- | --- |
| [flowapp/__init__.py](../../flowapp/flowapp/__init__.py) | 写问候逻辑，注册 Step 和应用入口 |
| [flowapp/_version.py](../../flowapp/flowapp/_version.py) | 示例应用的版本来源，打包和 `AppSpec` 共用 |
| [flowapp/default.yaml](../../flowapp/flowapp/default.yaml) | 声明输入参数，选择开放的入口 |
| [pyproject.toml](../../flowapp/pyproject.toml) | 安装 `flowapp` 命令，打包 YAML |
| [flowapp/skill/zh.yaml](../../flowapp/flowapp/skill/zh.yaml) | 为中文 Skill 提供问候示例与工具说明 |

## 1. 写一个 Step

从 `self.context.arguments` 读取参数，将结果写入 `self.context.response.answer`。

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

将 `FlowApp` 定义在模块顶层，方便 Worker 进程导入。[示例源码](../../flowapp/flowapp/__init__.py)还注册了中文 Skill 模板。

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

## 3. 启动并验证

确认 8080 端口空闲，在终端 A 运行 `flowapp start`。终端 B 使用相同的 Python 环境。

```sh
flowapp help name=demo
flowapp demo name=Flow
curl --json '{"name":"Flow"}' http://127.0.0.1:8080/demo
```

CLI 和 HTTP 都返回 `Hello, Flow!`。[MCP 和 Python 示例](../reference/01-api.md)

### 传入未声明的参数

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

## 4. 改成自己的工具（可选）

用 `flowapp daemon stop` 停止服务。将 `DemoStep.execute()` 的问候语改为 `f"你好，{name}！"`，再执行 `flowapp start job=demo name=Flow`。继续下一节前还原问候语。

下一步 → [自动生成 Skill](03-skill.md) · [文档首页](../index.md)
