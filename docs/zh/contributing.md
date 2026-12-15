# 开发与贡献

[English](../en/contributing.md)

修改前先复现目标场景。改动工具参数时，同时检查请求模型、`help`、MCP 工具发现、生成的 Skill 和文档示例。

## 准备环境

在 Linux 或 macOS、Python 3.11+ 的环境中，从仓库根目录执行。

```sh
pip install -e '.[dev]' -e ./docs/flowapp
pip check
flowapp start job=demo name=Flow
```

## 源码地图

| 目录 | 主要职责 |
| --- | --- |
| [core](../../flowllm/core/) | 应用装配、组件依赖、执行上下文、调度、事件与权限范围 |
| [jobs](../../flowllm/jobs/) / [steps](../../flowllm/steps/) | 执行方式、基础查询和管理操作 |
| [components](../../flowllm/components/) | 远程客户端、Daemon 客户端与机器信息 |
| [services](../../flowllm/services/) | CLI、HTTP、MCP 和服务鉴权 |
| [config](../../flowllm/config/) / [schema](../../flowllm/schema/) | 参数解析、配置加载和请求模型 |
| [builtin](../../flowllm/builtin/) / [plugin](../../flowllm/plugin/) | 内置注册、预设、Skill 语言资源和插件发现 |
| [daemon](../../flowllm/daemon/) / [task](../../flowllm/task/) | 工作区、Worker、任务队列、存储与子进程 |
| [示例](../flowapp/) / [测试](../../tests/) | 可安装的 FlowApp、单元测试与跨进程验证 |

## 增加一个内置工具

1. 先考虑在自己的应用里[注册 Step](getting-started/02-first-tool.md)。框架通用能力才放入内置目录。
2. 在 `steps/system/` 或 `steps/management/` 定义 Step。用输入模型描述参数，相关管理操作共用一个带 `action` 的 Job。
3. 需要共享资源时实现 [BaseComponent](../../flowllm/core/component.py)，组件间用 `bind()`，Step 用 `Ref`。
4. 更新相关包的 `__all__` 和[注册表](../../flowllm/builtin/__init__.py)，在[预设](../../flowllm/builtin/config/)配置 Job。审查默认可见性、角色限制和输出。
5. 补上成功、无权限、错误参数等测试，核对[内置工具表](reference/03-builtin-jobs.md)与实际调用结果。

## 检查与测试

```sh
python -m pytest tests/unit/test_build_skill.py tests/integration/test_flowapp.py -q
pre-commit run --all-files
python -m pyright
python -m pytest tests -q --cov
```

提交检查可能整理导入、格式和空白字符。检查差异后再暂存。`pre-commit run --all-files` 只检查 Git 追踪的文件，新文件可用 `pre-commit run --files 文件路径`。

使用隔离工作区和测试凭证。改服务或任务生命周期时，运行[真实重启测试](../../tests/integration/test_restart.py)，确认 Worker 已替换，Task 的 PID 保持且进度继续增长。

## 文档与示例

教程从一条能执行的命令或一段能运行的代码开始，说明预期结果。参数定义集中在[参考文档](reference/01-api.md)，其他页面链接过去。更新导航时检查 README、[中文首页](index.md)和各页的相对路径。

用 `flowapp build skill` 检查 `skills/flowapp/SKILL.md`，再用 `flowapp build skill language=zh` 检查同一份文件的中文版本。调整格式时修改[共用模板](../../flowllm/builtin/skill/SKILL.md.tmpl)，修改业务提示时编辑[应用配置](../flowapp/flowapp/default.yaml)。框架仓库不提交生成的 Skill。

### 克隆量徽章

[克隆量徽章](../figure/clones.svg)统计上次刷新时近 14 天的克隆总次数，未刷新时保留上次的值。在 GitHub CLI 已登录的环境运行 `python .github/scripts/update_clone_badge.py` 可手动刷新。在 Actions 中配置仅有本仓库管理信息读取权限的 `FLOWLLM_TRAFFIC_TOKEN` 后，[更新流程](../../.github/workflows/clone-badge.yml)每天刷新一次，只有图像变化时才把该 SVG 提交到 `main`。

## 构建与发布

```sh
python -m build
python -m twine check --strict dist/*
```

框架版本采用 `主版本.次版本.修订号` 三段式，只改 [flowllm/_version.py](../../flowllm/_version.py)。打包和运行时都从这里读取。文档中需要展示当前版本时，请引用 `flowllm.__version__` 或运行 `flowllm start job=version`。

[测试工作流](../../.github/workflows/unittest.yml)覆盖 Python 3.11、3.12 和 3.13。用 `--cov` 跑完整测试，检查 [pyproject.toml](../../pyproject.toml) 中设置的 70% 覆盖率门槛。发布前在干净环境安装构建出的 wheel，在仓库外验证 CLI、预设、Skill 资源和四种调用入口。

发布前确认标签与 `flowllm.__version__` 一致，并查看目标提交的[发布工作流](../../.github/workflows/python-publish.yml)。发布 GitHub Release 可能触发 PyPI 上传，预发布版也要先检查。

[文档首页](index.md) · [项目首页](../../README_ZH.md)
