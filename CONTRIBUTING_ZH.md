# 开发与贡献

[English](CONTRIBUTING.md)

反馈问题、建议新功能或咨询用法，可以用中文或英文[提交 Issue](https://github.com/FlowLLM-AI/flowllm/issues/new/choose)。安全问题请按照[私密报告指南](SECURITY_ZH.md)提交。

提交 PR 时，请说明用户能看到的变化和验证结果。修改应用的输入参数时，同步检查请求模型、`help`、MCP 工具列表、生成的 Skill 和示例。

## 准备环境

在 Linux 或 macOS 上使用 Python 3.11+，从仓库根目录执行。

```sh
pip install -e '.[dev]' -e ./flowdemo
pip check
```

## 源码地图

| 目录 | 主要职责 |
| --- | --- |
| [core](flowllm/core/) | 应用装配、组件依赖、执行上下文、调度、事件与权限范围 |
| [jobs](flowllm/jobs/) / [steps](flowllm/steps/) | 执行方式、基础查询和管理操作 |
| [components](flowllm/components/) | 远程客户端、Daemon 客户端与机器信息 |
| [services](flowllm/services/) | CLI、HTTP、MCP 和服务鉴权 |
| [config](flowllm/config/) / [schema](flowllm/schema/) | 参数解析、配置加载和请求模型 |
| [builtin](flowllm/builtin/) / [plugin](flowllm/plugin/) | 内置注册、预设、Skill 语言资源和插件发现 |
| [daemon](flowllm/daemon/) / [task](flowllm/task/) | 工作区、Worker、任务队列、存储与子进程 |
| [示例](flowdemo/) / [测试](tests/) | 可安装的 FlowDemo、单元测试与跨进程验证 |

## 增加一个内置 Job

1. 先考虑在自己的应用里[注册 Step](docs/zh/getting-started/02-first-app.md)。框架通用能力才放入内置目录。
2. 在 `steps/system/` 或 `steps/management/` 定义 Step。用输入模型描述参数，相关管理操作共用一个带 `action` 的 Job。
3. 需要共享资源时实现 [BaseComponent](flowllm/core/component.py)，组件间用 `bind()`，Step 用 `Ref`。
4. 用 `@register("名称")` 标记实现类，通过[内置模块](flowllm/builtin/__init__.py)的 `__all__` 导出。在[预设](flowllm/builtin/config/)中配置 Job，检查默认可见性、角色限制和输出。
5. 补上成功、无权限、错误参数等测试，核对[内置工具表](docs/zh/reference/03-builtin-jobs.md)与实际调用结果。

## 检查与测试

```sh
python -m pytest tests/unit/test_build_skill.py tests/integration/test_flowdemo.py -q
pre-commit run --all-files
python -m pyright
python -m pytest tests -q --cov
```

检查钩子修改的内容。未跟踪的文件用 `pre-commit run --files 文件路径` 检查。

[测试工作流](.github/workflows/ci-python-tests.yml)在 Python 3.11、3.12 和 3.13 上安装构建好的 wheel。Python 3.11 还会按 `pyproject.toml` 中每个直接运行时依赖的最低版本再测一遍。可在干净的 Python 3.11 环境中用相同的依赖版本验证 FlowDemo。

```sh
pip install packaging
constraints=$(mktemp)
python .github/scripts/minimum_dependencies.py > "$constraints"
pip install -c "$constraints" -e '.[dev]' -e ./flowdemo
python -m pytest tests/integration/test_flowdemo.py -q
```

使用隔离工作区和测试凭证。改服务或任务生命周期时，运行[真实重启测试](tests/integration/test_restart.py)，确认 Worker 已替换，Task 的 PID 保持且进度继续增长。

## 文档与示例

示例应能直接运行，参数定义放在[参考文档](docs/zh/reference/01-api.md)。移动页面时同步更新中英文 README 和[文档首页](docs/zh/index.md)。

在终端 A 启动 `flowdemo start`，终端 B 用 `flowdemo health_check` 验证，再执行 `flowdemo build_skill language=zh --output skills/flowdemo/SKILL.md`。将 `zh` 改为 `en` 验证英文。对照[本地生成结果](docs/zh/getting-started/03-skill.md)时检查示例和默认值。调整格式时修改[共用模板](flowllm/builtin/skill/SKILL.md.tmpl)，修改业务提示时编辑[应用配置](flowdemo/flowdemo/default.yaml)。完成后在启动目录执行 `flowdemo daemon stop`。框架仓库不提交生成的 Skill。

### 预览 GitHub Pages

[网站](website/)从仓库根目录的 `README.md` 和 `CONTRIBUTING.md` 生成英文 README 和贡献指南，中文版对应 `README_ZH.md` 和 `CONTRIBUTING_ZH.md`。首页简介来自两份 README，FlowDemo 页面来自 `flowdemo/`，其他指南来自 `docs/en/` 和 `docs/zh/`。

根目录 README 中的文档链接指向 GitHub Pages。构建时会转成相对路径，方便本地预览。准备好 Node.js 22 和 Python，在仓库根目录运行以下命令。

```sh
npm ci --prefix website --ignore-scripts
npm run build --prefix website
npm test --prefix website
python -m http.server 4178 --bind 127.0.0.1 --directory website/dist
```

打开 `http://127.0.0.1:4178/` 预览，修改后重新构建。无需提交 `website/dist/`。

[文档检查](.github/workflows/ci-docs.yml)验证拉取请求，[发布流程](.github/workflows/deploy-docs.yml)从 `main` 发布到[官网](https://flowllm-ai.github.io/flowllm/zh/)。两者使用[同一套构建和测试](.github/workflows/_build-docs.yml)，检查链接、中英文页面和栏目导航。也可以在 GitHub Actions 中手动运行。

### 克隆量徽章

[徽章](docs/figure/clones.svg)显示上次刷新时近 14 天的克隆总次数。登录 GitHub CLI 后运行 `python .github/scripts/update_clone_badge.py` 可手动刷新。为 Actions 配置仅有仓库管理信息读取权限的 `FLOWLLM_TRAFFIC_TOKEN` 后，[每日刷新流程](.github/workflows/clone-badge.yml)只在徽章内容变化时提交 SVG。

## 构建与发布

从空的 `dist/` 目录开始构建。[发布包检查脚本](.github/scripts/check_distributions.py)要求恰好有一个 FlowLLM wheel 和一个源码包，两者的版本号都要与源码完全一致。传入 `--tag TAG` 可同时检查发布标签，标签可以带 `v` 前缀。

```sh
python -m build
python -m twine check --strict dist/*
python .github/scripts/check_distributions.py
```

框架版本采用 `主版本.次版本.修订号` 三段式，只改 [flowllm/_version.py](flowllm/_version.py)。打包和运行时都从这里读取。文档中需要展示当前版本时，请引用 `flowllm.__version__` 或运行 `flowllm start job=version`。

用 `--cov` 跑完整测试，检查 [pyproject.toml](pyproject.toml) 中设置的 70% 覆盖率门槛。发布前在干净环境安装构建出的 wheel，在仓库外验证 CLI、预设、Skill 资源和四种调用入口。

发布前核对标签与 `flowllm.__version__`，并检查[发布工作流](.github/workflows/release-python.yml)。检查通过后，工作流会将测试过的 wheel 和源码包附到 GitHub Release。预发布只上传到 GitHub，正式发布还会将同一批文件上传到 PyPI。

[文档首页](docs/zh/index.md) · [项目首页](README_ZH.md)
