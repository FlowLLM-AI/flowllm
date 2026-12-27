# 开发与贡献

[English](CONTRIBUTING.md)

反馈问题、建议新功能或咨询用法，可以用中文或英文[提交 Issue](https://github.com/FlowLLM-AI/flowllm/issues/new/choose)。安全问题请按照[私密报告指南](SECURITY_ZH.md)提交。

提交 PR 时，请说明用户能看到的变化和验证结果。修改应用的输入参数时，同步检查请求模型、`help`、MCP 工具列表、手写 Skill 和示例。

## 准备环境

使用 Linux 或 macOS 和 Python 3.11 及以上版本。在 `../ReMe2` 准备包含共享 `app/` 的 ReMe 源码，也可调整 `--source`。开发命令会在本地创建目录链接。发布的 FlowLLM wheel 自带框架代码，安装时无需 ReMe。

```sh
python scripts/sync_framework.py --source ../ReMe2
python -m pip install -e '.[dev]' -e ./flowdemo
python -m pip check
```

在 [AGENTS.md](AGENTS.md) 中查看开发约定。共享框架链接指向 ReMe 的工作区，修改链接里的文件会直接改变那份源码。

## 源码地图

| 目录 | 主要职责 |
| --- | --- |
| [FlowLLM](flowllm/) | 公开导入、包元数据和 CLI 入口 |
| [共享应用框架](https://github.com/agentscope-ai/ReMe/tree/ab2c2812c42ac2b0e18775c76623613ae7b4f924/app) | 注册、请求、配置、组件、任务、服务、插件和调度 |
| [同步脚本](scripts/sync_framework.py) | 链接开发源码或按锁定提交准备发布 |
| [新闻插件](examples/news/) | 拥有独立入口和清单的安装示例 |
| [示例](flowdemo/) / [测试](tests/) | 可安装的 FlowDemo、单元测试与跨进程验证 |

## 增加一个内置 Job

1. 先考虑在自己的应用里[注册 Step](docs/zh/developers/first-app.md)。框架通用能力才放入内置目录。
2. 通用框架逻辑在 ReMe 的 `app/` 开发，业务逻辑留在应用或插件中。输入字段在 `Request` 子类声明，结果从 `execute(self, ctx)` 返回。
3. 使用 `Ref` 声明组件引用。启动前校验依赖和运行参数。
4. 用 `@register("name")` 注册实现，将直接定义实现的模块加入 `backends`。内部任务设置 `expose: false`。
5. 补上成功、无权限、错误参数等测试，核对[内置工具表](docs/zh/reference/builtin-jobs.md)与实际调用结果。

## 检查与测试

修改框架默认值后，运行 `python -m flowllm.app.config > docs/defaults.yaml` 并核对差异。

```sh
python -m pytest tests/integration/test_flowdemo.py -q
python -m flowllm.app.config | diff -u docs/defaults.yaml -
pre-commit run --all-files
python -m pyright
python -m pytest tests -q --cov
```

检查钩子修改的内容。未跟踪的文件用 `pre-commit run --files 文件路径` 检查。

[测试工作流](.github/workflows/ci-python-tests.yml)在 Python 3.11、3.12 和 3.13 上安装构建好的 wheel。Python 3.11 还会按 `pyproject.toml` 中每个直接运行时依赖的最低版本再测一遍。可在干净的 Python 3.11 环境中用相同的依赖版本验证 FlowDemo。

```sh
python -m pip install packaging
constraints=$(mktemp)
python scripts/minimum_dependencies.py > "$constraints"
python -m pip install -c "$constraints" -e '.[dev]' -e ./flowdemo
python -m pytest tests/integration/test_flowdemo.py -q
```

使用隔离工作区和测试凭证。改服务或任务生命周期时，运行[真实重启测试](tests/integration/test_restart.py)，确认 Worker 已替换，Task 的 PID 保持且进度继续增长。

## 文档与示例

示例应能直接运行，参数定义放在[参考文档](docs/zh/reference/interfaces.md)。移动页面时同步更新中英文 README 和[文档首页](docs/zh/index.md)。

在终端 A 启动 `flowdemo start`。终端 B 核对 `flowdemo health_check`、`flowdemo help name=greet` 和 `flowdemo greet name=Flow`。同步维护[手写 Skill](docs/zh/guide/skill.md) 和 MCP 工具发现。

### 预览 GitHub Pages

[网站](website/)从仓库根目录的 `README.md` 和 `CONTRIBUTING.md` 生成英文 README 和贡献指南，中文版对应 `README_ZH.md` 和 `CONTRIBUTING_ZH.md`。FlowDemo 页面来自 `flowdemo/`。首页从双语文档中提取带 `<!-- example … -->` 标记的代码块。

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

使用干净的发布目录。固定版本前先处理 ReMe 的 `app/` 和 `LICENSE` 下尚未提交的变更。选定本次使用的 ReMe main 提交，运行 `python scripts/sync_framework.py --source ../ReMe2 --pin`，本次发布记录 `framework.lock`。重建时用 `--locked` 复用同一提交。检查包中的 `flowllm/app/SOURCE`、许可及 YAML 资源。使用空的 `dist/` 目录执行[归档检查](scripts/check_distributions.py)。

```sh
python -m build
python -m twine check --strict dist/*
python scripts/check_distributions.py
```

框架版本采用 `主版本.次版本.修订号` 三段式，只改 [flowllm/_version.py](flowllm/_version.py)。打包和运行时都从这里读取。文档中需要展示当前版本时，请引用 `flowllm.__version__` 或运行 `flowllm run version`。

用 `--cov` 跑完整测试，检查 [pyproject.toml](pyproject.toml) 中设置的 70% 覆盖率门槛。发布前在干净环境安装构建出的 wheel，在仓库外验证 CLI、包内默认配置、插件清单和四种调用入口。

发布前核对标签与 `flowllm.__version__`，并检查[发布工作流](.github/workflows/release-python.yml)。检查通过后，工作流会将测试过的 wheel 和源码包附到 GitHub Release。预发布只上传到 GitHub，正式发布还会将同一批文件上传到 PyPI。

[文档首页](docs/zh/index.md) · [项目首页](README_ZH.md)
