# 开发与贡献

[English](CONTRIBUTING.md)

反馈问题、建议新功能或咨询用法，可以用中文或英文[提交 Issue](https://github.com/FlowLLM-AI/flowllm/issues/new/choose)。安全问题请按照[私密报告指南](SECURITY_ZH.md)提交。

提交 PR 时，请说明用户能看到的变化和验证结果。修改应用的输入参数时，同步检查请求模型、`help`、MCP 工具列表、手写 Skill 和示例。

## 准备环境

使用 Linux 或 macOS，安装 Python 3.11+。FlowLLM 提供开发接口，底层运行由 `reme-app` 负责。FlowDemo 依赖 `flowllm`。一起安装命令行工具和问候示例。需要 Agent SDK 时安装 `flowllm[agents]`。

最低版本测试按 [pyproject.toml](pyproject.toml) 的下限安装依赖。

```sh
pip install -e '.[dev]' -e ./examples
pip check
```

跨仓联合开发时，在共用环境里进入 FlowLLM 根目录，执行 `pip install --config-settings editable_mode=strict -e .`。这样其他项目的 Pyright 能找到本地代码。新增或删除模块后，重新执行这条命令。

开发约定见 [AGENTS.md](AGENTS.md)。应用开发接口在此验证，通用运行逻辑在 `reme-app` 中测试。

## 源码地图

| 目录 | 主要职责 |
| --- | --- |
| [FlowLLM](flowllm/) | 公开导入、包元数据和 CLI 入口 |
| [共享应用框架](https://github.com/agentscope-ai/ReMe/tree/main/app/src) | 注册、请求、配置、组件、任务、服务、插件和调度 |
| [应用入口](flowllm/core/application.py) | `FlowLLMApp` 声明应用名、版本、标识和默认配置 |
| [核心接口](flowllm/core/__init__.py) | 命令行解析、HTTP 和 MCP 客户端、HTTP 服务和 Daemon 客户端 |
| [Machine 插件](flowllm/plugins/machine/) | 主机指标、输入校验和按需采样 |
| [问候插件](examples/flowdemo/plugins/greeting/) | FlowDemo 默认启用的双语问候和语言列表 |
| [新闻插件](examples/flowdemo/plugins/news/) | 随 FlowDemo 安装，同一份插件清单为两个应用提供可选功能 |
| [示例](examples/) / [测试](tests/) | 可安装的 FlowDemo、单元测试与跨进程验证 |

## 增加应用 Job

1. 在自己的应用或插件里[注册 Step](docs/zh/developers/first-app.md)。
2. 对外接口由 `flowllm` 维护，通用运行逻辑在 `reme-app` 开发，业务逻辑留在应用或插件中。输入字段在 `Request` 子类声明，结果从 `execute(self, ctx)` 返回。
3. 使用 `Ref` 声明组件引用。启动前校验依赖和运行参数。
4. 用 `@register("name")` 注册实现，将直接定义实现的模块加入 `backends`。内部任务设置 `expose: false`。
5. 测试成功、无权限和错误参数等情况，对照服务验收 [Job 文档](docs/zh/reference/builtin-jobs.md)。

## 检查与测试

同时验证默认配置和不启用任何插件的配置。

```sh
flowllm config check
flowllm config check 'plugins=[]'
pre-commit run --all-files
python -m pyright
python -m pytest tests -q --cov
```

检查钩子修改的内容。未跟踪的文件用 `pre-commit run --files 文件路径` 检查。

[测试工作流](.github/workflows/ci-python-tests.yml)在 Python 3.11、3.12 和 3.13 上安装两个已构建的 wheel，在仓库外运行测试。Python 3.11 还会按 `pyproject.toml` 中每个直接运行时依赖的最低版本再测一遍。可在干净的 Python 3.11 环境中用相同的依赖版本验证 FlowDemo。

```sh
pip install packaging
constraints=$(mktemp)
python scripts/minimum_dependencies.py > "$constraints"
pip install -c "$constraints" -e '.[dev]' -e ./examples
python -m pytest tests/integration/test_flowdemo.py -q
```

使用隔离的工作区和测试凭据。[FlowLLM 集成测试](tests/integration/test_flowllm.py)验证主机指标在 CLI、HTTP 和 MCP 上的可见性。[FlowDemo 测试](tests/integration/test_flowdemo.py)验证问候、鉴权以及两个应用按需加载 News 插件的行为。Daemon、CLI 和调度器生命周期的通用测试在 `reme-app` 中维护。

改动容器配置时，按[本地 Docker 步骤](docs/zh/start/quickstart.md#docker)验证。使用令牌确认 `version` 可用，`machine_status` 仍保持私有。

## 文档与示例

示例应能直接运行，参数定义放在[参考文档](docs/zh/reference/interfaces.md)。移动页面时同步更新中英文 README 和[文档首页](docs/zh/index.md)。

在终端 A 启动 `flowdemo start`。终端 B 核对 `flowdemo health_check`、`flowdemo help name=greet` 和 `flowdemo greet name=Flow`。同步维护[手写 Skill](docs/zh/guide/skill.md) 和 MCP 工具发现。

### 预览 GitHub Pages

[网站](website/)从仓库根目录的 `README.md` 和 `CONTRIBUTING.md` 生成英文 README 和贡献指南，中文版对应 `README_ZH.md` 和 `CONTRIBUTING_ZH.md`。FlowDemo 页面来自 `examples/`。首页从双语文档中提取带 `<!-- example … -->` 标记的代码块。

新增文章时，在 `docs/en/<栏目>/<文章>.md` 和 `docs/zh/<栏目>/<文章>.md` 下创建互链的译文。在[导航表](website/navigation.mjs)里选择一个分组，加入文章名，再更新两份文档总览和[站点测试](website/tests/site.test.mjs)。

根目录 README 中的文档链接指向 GitHub Pages。构建时会转成相对路径，方便本地预览。准备好 Node.js 22 和 Python，在仓库根目录运行以下命令。

```sh
npm ci --prefix website --ignore-scripts
npm run build --prefix website
npm test --prefix website
python -m http.server 4178 --bind 127.0.0.1 --directory website/dist
```

打开 `http://127.0.0.1:4178/` 预览，修改后重新构建。无需提交 `website/dist/`。

[文档检查](.github/workflows/ci-docs.yml)验证拉取请求，[发布流程](.github/workflows/deploy-docs.yml)从 `main` 发布到[官网](https://flowllm-ai.github.io/flowllm/zh/)。两者使用[同一套构建和测试](.github/workflows/_build-docs.yml)，检查链接、中英文页面和栏目导航。也可以在 GitHub Actions 中手动运行。

## 构建与发布

从空的 `dist/` 和 `examples/dist/` 目录开始构建。[发行包检查](scripts/check_distributions.py)会核对每个包的代码、资源和入口，确保两个包互相独立。`examples/dist/` 的 FlowDemo 仅供测试，发布时只使用 `dist/` 中的 FlowLLM。

```sh
python -m build
python -m build ./examples
python -m twine check --strict dist/* examples/dist/*
python scripts/check_distributions.py
```

应用版本采用 `主版本.次版本.修订号` 三段式，只改 [flowllm/_version.py](flowllm/_version.py)。打包和运行时都从这里读取。文档中需要展示当前版本时，请引用 `flowllm.__version__` 或运行 `flowllm run version`。

用 `--cov` 跑完整测试，检查 [pyproject.toml](pyproject.toml) 中设置的 70% 覆盖率门槛。发布前在干净环境安装构建出的 wheel，在仓库外验证 CLI、包内默认配置、插件清单和四种调用入口。

发布前核对标签与 `flowllm.__version__`，并检查[发布工作流](.github/workflows/release-python.yml)。检查通过后，工作流会将测试过的 wheel 和源码包附到 GitHub Release。预发布只上传到 GitHub，正式发布还会将同一批文件上传到 PyPI。
