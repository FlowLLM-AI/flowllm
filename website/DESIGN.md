# FlowLLM 官网与文档维护指南

读者从 [FlowLLM 首页](https://flowllm-ai.github.io/flowllm/zh/) 进入时，先决定是运行发布包还是学习源码示例。文档站只展示预先生成的说明、命令和样例结果，不会连接访问者的本机服务。英文首页位于 `/flowllm/`，中文首页位于 `/flowllm/zh/`。

[首页分镜](#home) · [完整目录](#tree) · [阅读与交互](#reader) · [文件、网址与验收](#delivery)

<a id="home"></a>

## 共用主题

[公共包](theme/README.md)提供首页布局、文档三栏、字体、图示放大、代码复制、搜索和语言切换。FlowLLM 在 `website` 内通过 npm workspace 引用它，Finance MCP 与 AxonX 各自锁定版本。站点保留自己的导航、地址和业务演示。修改公共交互后，在三个站分别验证，进度见 [TODO](TODO.md)。

## 首页分镜

参考 [ReMe](https://reme.agentscope.io/zh/) 把安装、执行、核对结果和下一步串在同一个任务里的方式。FlowLLM 的任务是运行一个服务，在多个入口复现同一个 Job，再把插件交给另一个应用使用。

| 区域 | 读者动作 | 预期结果与内容来源 |
| --- | --- | --- |
| 首屏 | 选择安装 FlowLLM 或查看源码示例 | 版本号来自 [版本文件](../flowllm/_version.py)，Python 要求来自 [包元数据](../pyproject.toml)。选择 CLI、HTTP、MCP 或 SDK 时联动请求示例和执行路径。 |
| 发布包 `#install` | 在终端 A 安装并启动主包，终端 B 验证和停止 | [快速开始](../docs/zh/start/quickstart.md) 的 `release`、`verify`、`stop`。提示检查 `answer.ready`，并解释 Machine 默认隐藏。 |
| 源码 `#examples` | 单独从仓库安装主包和示例，启动 FlowDemo，选择调用方式 | 快速开始中的 `setup`、`start`、`run`，以及[接口参考](../docs/zh/reference/interfaces.md)中的 `http`、`mcp`、`sdk`、`response`。SDK 使用当前进程，其他三个入口访问已启动的服务。 |
| 插件 `#news` | 在原启动目录停服，启动时选择 News，提交来源列表 | [统计消息](../docs/zh/start/news.md)的 `newsStart`、`newsCall`、`newsResult`。计数只反映本次输入。 |
| Agent `#skill` | 查询服务参数，预览 Skill、Markdown 和预期调用 | [手写 Skill](../docs/zh/guide/skill.md) 的 `inspect`、`excerpt` 和[接入 Agent](../docs/zh/guide/agents.md) 的 `agent`。展示语言选择和问候，实际权限取决于服务配置。 |
| 执行路径 `#request` | 顺着客户端、Job、Step 和组件逐层查看 | [项目 README](../README_ZH.md) 的 `tool` 片段对应 [GreetStep](../examples/flowdemo/core/steps/greetings.py) 与 [Greeter](../examples/flowdemo/core/components/greeter.py)。 |
| 文档地图 `#docs` | 按主题进入具体文章 | [导航表](navigation.mjs) 生成全部栏目，手机默认展开第一个栏目。 |

如需更换首页命令，先在对应中文和英文文档中修改标有 `<!-- example … -->` 的代码块。[构建器](build.mjs)检查示例名、重复项、Job 名字和翻译链接。安装路线相互独立。发布包提供 `flowllm`，只有安装了 [examples](../examples/) 才会有 `flowdemo` 和 News 的两个入口。两个服务默认都监听本机 8080 端口，切换前必须停掉上一个服务，或选择另一端口。

### 图示

[原有 Logo](../docs/figure/logo.svg) 和 [首页插图](theme/chip.mjs) 使用同一个 F 标记。根目录与示例 README、文档概览共用[问候请求图](../docs/figure/flowllm-design-animated.svg)。图中 SDK 直达应用，只有 CLI、HTTP、MCP 经过服务。右侧三个图层对应 `greet`、`GreetStep` 和 `Greeter`。动画轮流演示四个入口，每轮 16 秒，共两轮。关闭动画时仍能读出入口、执行路径和结果。

SVG 内的标题、描述、正文和图例统一使用英文。画布保持透明，图标、图层和内容块保留填色，避免添加整幅矩形底色。代码和连线不得遮挡说明。图内不加载外部资源，避免在 GitHub 图片代理下失效。测试浅色、深色和减少动态效果三种情况。中英文页面各自提供图片替代文本。

<a id="tree"></a>

## 完整目录

[导航表](navigation.mjs)的栏目、分组和页面键生成顶栏、侧栏、首页地图、手机菜单、上下篇与搜索范围。两个语言版本各有五个栏目、十二个分组、二十三篇正文和一个独立首页。以下链接指向中文原文，英文位于同名路径。

| 栏目 | 分组 | 阅读顺序 |
| --- | --- | --- |
| 快速开始 | 开始使用 | [认识 FlowLLM](../docs/zh/index.md) → [安装与启动](../docs/zh/start/quickstart.md) |
| 快速开始 | 动手实践 | [FlowDemo 示例](../examples/README_ZH.md) → [在两个应用中复用 News](../docs/zh/start/news.md) → [体验 Web 页面](../docs/zh/start/web.md) |
| 工作原理 | 应用结构 | [架构](../docs/zh/concepts/architecture.md) → [Step 与组件](../docs/zh/concepts/steps.md) |
| 工作原理 | 执行方式 | [Job 与调度](../docs/zh/concepts/jobs.md) → [独立任务](../docs/zh/concepts/tasks.md) |
| 使用手册 | 参考应用 | [主机指标](../docs/zh/guide/machine.md) |
| 使用手册 | Agent 接入 | [连接 Agent](../docs/zh/guide/agents.md) → [编写 Skill](../docs/zh/guide/skill.md) |
| 使用手册 | 部署与维护 | [部署](../docs/zh/guide/deployment.md) → [监控与排障](../docs/zh/guide/troubleshooting.md) |
| 开发者 | 编写应用 | [第一个应用](../docs/zh/developers/first-app.md) → [嵌入](../docs/zh/developers/embedding.md) |
| 开发者 | 开发插件 | [开发插件](../docs/zh/developers/plugins.md) → [验证插件](../docs/zh/developers/testing.md) |
| 开发者 | 开源项目 | [项目 README](../README_ZH.md) → [参与贡献](../CONTRIBUTING_ZH.md) |
| API 参考 | 请求与响应 | [CLI、HTTP、MCP 和 SDK](../docs/zh/reference/interfaces.md) |
| API 参考 | 配置与命令 | [配置](../docs/zh/reference/configuration.md) → [内置 Job](../docs/zh/reference/builtin-jobs.md) |

<a id="reader"></a>

## 阅读与交互

- [页面模板](theme/pages.mjs)为桌面提供所属栏目的分组侧栏、正文与页内目录。宽度达到 960 像素时，左侧只列当前栏目的可折叠分组。更窄时分组进入菜单。宽度不超过 1150 像素时，本页目录折叠到正文上方。上下篇只在当前栏目内移动。
- 在相同窗口宽度下，从首页依次打开五个栏目、切换语言再点站标返回。站标、搜索入口和工具按钮的位置应保持一致。搜索框空间不足时先收起快捷键提示，再收起文字。
- [站点脚本](theme/assets/site.js)支持 `Ctrl/Cmd + K` 搜索、箭头选择、回车跳转和 `Esc` 关闭。搜索使用当前语言的索引，可限定当前栏目。命中折叠示例时展开全部外层折叠块。
- 切换语言时，按相同层次和顺序对应两份正文的标题。两种语言中的示例应处在相同位置。翻译时要同时核对锚点、最终跳转和示例参数。
- 查看源码应打开当前文章真实的 Markdown 文件。正文底部的文件路径直接指向相关实现、配置或验证脚本。ReMe 的框架链接使用能查到 `reme/app/` 的固定版本。调整实现路径时先确认对应源码存在。
- 点开图示后，窄屏可左右移动查看细节。按“适应屏幕”查看全图，使用关闭按钮或 `Esc` 回到正文。表格和长代码在各自区域内滚动，不能撑宽整页。
- 浅色与深色遵循[基础样式](theme/assets/base.css)。首页和文档的布局分别由[首页基础样式](theme/assets/home.css)及[项目样式](assets/landing.css)、[阅读样式](theme/assets/docs.css)维护。

<a id="delivery"></a>

## 文件、网址与验收

普通文档位于 `docs/{en,zh}/<tab>/<key>.md`。展示标题或分组调整不影响地址。以下为非标准路径的映射，中文网址在表中地址前增加 `zh/`。

| 源文件 | 站点相对路径 |
| --- | --- |
| [首页模板](landing.mjs) | `./` |
| `docs/{en,zh}/index.md` | `start/overview/` |
| `examples/README{,_ZH}.md` | `start/flowdemo/` |
| `README{,_ZH}.md` | `developers/readme/` |
| `CONTRIBUTING{,_ZH}.md` | `developers/contributing/` |

正文优先使用相对路径。根 README 面向 GitHub 和 PyPI，使用完整公开网址。构建器把站内链接还原为预览路径，把源码和目录链接转到 GitHub，复制共用图示、本地字体和许可证。`website/dist/` 是生成目录，不提交。

在仓库根目录运行以下命令。

```sh
npm ci --prefix website
npm run build --prefix website
npm test --prefix website
python -m http.server 4178 --bind 127.0.0.1 --directory website/dist
```

1. [站点测试](tests/site.test.mjs)应覆盖全部 48 个页面。核对站内链接、搜索锚点、语言切换、分组、翻页、源码、英文 SVG、README 入口和首页示例。
2. 在本机检查两个语言首页的复制按钮和命令切换。用独立环境验证发布包的服务检查，再从源码验证问候、News、Web 页面和 Machine。检查 CLI、HTTP、MCP 和 SDK 返回的业务结果。
3. 在桌面和手机分别检查两种主题、折叠菜单、搜索、表格、放大图片和代码复制。在浏览器中查看静态图、动画中间帧和结束帧。
4. 发布前参考[贡献指南](../CONTRIBUTING_ZH.md)和 [GitHub Pages 工作流](../.github/workflows/deploy-docs.yml)。站点构建和 Python 包发布分开。
