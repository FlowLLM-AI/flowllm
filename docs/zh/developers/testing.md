# 验证插件

[English](../../en/developers/testing.md)

先用 [News 示例](../start/news.md)验证环境，再换成自己的插件。示例包给两个应用提供同一份 News 实现。在干净的环境中进入仓库根目录。

## 1. 核对安装来源与启动计划

```sh
pip install -e '.[dev]' -e ./examples
pip show flowdemo
flowdemo plugin list name=news
flowllm plugin list name=news
flowllm config check 'plugins=["news"]'
```

两份清单的 `distribution` 都应为 `flowdemo`，`module` 都应为 `flowdemo.plugins.news`。默认计划中 `selected` 是 `false`。最后一条命令显式选择插件，检查配置后退出。修改入口后重新安装[示例项目](../../../examples/pyproject.toml)。修改[清单](../../../examples/flowdemo/plugins/news/plugin.yaml)后重启服务。

## 2. 区分发现、启用和权限

| 检查项 | 预期现象 | 异常时先看哪里 |
| --- | --- | --- |
| 发现 | 两个应用都能列出 News | Python 环境和插件入口组 |
| 启用 | `config check` 通过 | 包内资源、相对模块名和声明的依赖 |
| 对外开放 | 在启用 News 的服务上运行 `flowllm help name=news_report` 能看到 `sources` | 服务地址和 Job 的 `enabled`、`expose` |
| 执行 | 三个输入得到两组计数 | [Step](../../../examples/flowdemo/plugins/news/steps/report.py) 和它引用的组件 |

再使用[仅限内部调用的配置](plugins.md)，确认原有的默认 Job 仍然存在。即便验证了令牌，客户端也只能调用已公开的 Job。

## 3. 对照各个客户端

```sh
python -m pytest tests/integration/test_flowdemo.py -q -k news
```

[集成测试](../../../tests/integration/test_flowdemo.py)启动临时服务，核对 CLI、HTTP、MCP 与应用内调用的结果，也会直接加载两份插件指南里的 YAML。发布前按[贡献指南](../../../CONTRIBUTING_ZH.md)构建主包和示例包，再用[检查脚本](../../../scripts/check_distributions.py)核对两个包的入口和资源。只有参考应用对外发布。
