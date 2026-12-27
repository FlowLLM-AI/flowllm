# FlowLLM 官网与文档维护指南

**站点设计与维护**　[首页分镜](#home) · [完整目录](#tree) · [页面交互](#reader) · [文件、网址与验收](#delivery)

产品首页独立于文档，顶栏有 **5 个 Tab，10 个分组，20 篇文档**。中英文结构相同。每种语言有 17 篇独立文档，另外 3 页复用项目 README、FlowDemo README 和贡献指南。首页由左上角 FlowLLM Logo 打开，单独计算。

首页先说明 FlowLLM 是 `reme.app` 的参考应用与开发手册，再用独立应用 FlowDemo 介绍四种入口。Machine 插件的设计和授权放在[插件教程](../docs/zh/developers/plugins.md)。开发者写好一次 `greet`，终端、HTTP 客户端、MCP 工具和 Python 程序都能调用。再根据同一个应用的帮助编写 `SKILL.md`，让 Agent 知道自己可以调用哪些命令、需要传什么参数。

| 顶栏顺序 | 用户打开它想解决什么问题 | 左侧分组 | 篇数 | 默认打开 |
| --- | --- | --- | ---: | --- |
| [快速开始](../docs/zh/index.md) · Get started | 我能用它做什么，怎样试一次？ | 开始使用、动手实践 | 4 | 认识 FlowLLM |
| [工作原理](../docs/zh/concepts/architecture.md) · How it works | 一次调用怎么执行，工作交给谁？ | 应用结构、执行方式 | 4 | 核心概念与架构 |
| [使用手册](../docs/zh/guide/skill.md) · User guide | 怎样给 Agent 使用，怎样让服务稳定运行？ | Agent 接入、部署与维护 | 4 | 编写 Skill |
| [开发者](../docs/zh/developers/first-app.md) · Developers | 怎样写应用、接入已有系统或贡献代码？ | 开发与扩展、开源项目 | 5 | 开发第一个应用 |
| [API 参考](../docs/zh/reference/interfaces.md) · API reference | 参数怎么填、权限怎么配、错误在哪看？ | 请求与响应、配置与命令 | 3 | 调用接口 |

### 设计依据

首页和目录参考了 [ReMe](https://github.com/agentscope-ai/ReMe) 的文档设计。FlowLLM 的导航按读者要完成的任务组织，具体顺序见[导航表](navigation.mjs)，页面由[首页模板](landing.mjs)、[构建脚本](build.mjs)和[文档模板](pages.mjs)生成。

| ReMe 的设计 | FlowLLM 的取舍 |
| --- | --- |
| `docs/.vitepress/theme/HomePage.vue` 用产品主张、可点能力图、连续示例、下一步串起首页 | 保留 FlowLLM 的渐变 F 和分层插图。把安装、启动、调用移到同一屏，缩短从看到首页到跑通示例的距离 |
| `docs/.vitepress/routes.mjs` 与双语词典定义 Tab、分组和顺序。快速开始分「开始使用、动手实践」，工作原理分整体架构、基础设施、索引和上下文 | 前两栏沿用这种读者顺序，内容换为 FlowDemo、应用结构和执行方式 |
| 使用手册按接入、操作、配置、维护分组。开发者按开发、扩展、验证、示例、开源项目分组 | 日常使用、应用开发和参数查询各有入口。接口、配置和内置 Job 三篇长文单设 API 参考 |
| 提示词按智能体、技能、工具浏览。评测与研究按论文、任务与性能分组。博客从文章列表进入 | FlowLLM 已有的 Skill 编写和工具参数分别进入使用手册与 API 参考。首版不设缺少独立内容的提示词、评测与研究、博客栏目 |
| `github-pages/DESIGN.md` 与 `DOCS_DISCUSSION.md` 记录首页、导航和逐页目标 | 下面把站点目录、正文分工、源文件和可检查的结果放在同一份方案中 |

<a id="home"></a>

## 一、首页怎么设计

首页按五个问题展开。第一次访问时可以一直往下读，已有明确目标的读者可以从顶栏或首屏插图直达。

| 顺序 | 读者的问题 | 主操作 | 页面位置 |
| --- | --- | --- | --- |
| 1 | 同一份代码能用在哪？ | 选择一种调用方式 | 英文根页或中文 `zh/` |
| 2 | 我怎样亲手试一次？ | 复制安装、启动、调用命令 | `#examples` |
| 3 | Agent 怎么知道有哪些命令？ | 看手写的 Skill 和调用记录 | `#skill` |
| 4 | 如何换成自己的业务？ | 看请求经过的类和配置 | `#request` |
| 5 | 下一篇读什么？ | 按五个栏目选择文章 | `#docs` |

### 1. 首屏先让人看懂产品

```text
[渐变 F  FlowLLM]   [搜索文档   ⌘ K]       快速开始   工作原理   使用手册   开发者   API 参考    语言   主题   GitHub
─────────────────────────────────────────────────────────────────────────────────────────────────────
       FlowLLM   v0.5.0                                        CLI             HTTP
                                                                 ╲             ╱
       一套 Python 代码
       四种调用方式                                 MCP ────── [分层的 F] ────── Python SDK

       FlowLLM 是 reme.app 的参考应用和开发手册。           ╱             ╲
       跟着示例开发插件，四个入口共用一份代码。        Agent Skill       Job 与 Step

       [ 查看示例 ↓ ]   快速开始 ›
       Python 3.11+   ·   Linux / macOS
─────────────────────────────────────────────────────────────────────────────────────────────────────
                                          FlowDemo
                                    让 FlowDemo 说声你好
```

| 元素 | 中文文案 | 英文文案 | 行为 |
| --- | --- | --- | --- |
| 产品名 | FlowLLM + 当前版本 | FlowLLM + 当前版本 | 版本号取自[版本文件](../flowllm/_version.py)，Python 要求取自[包元数据](../pyproject.toml) |
| 两行标题 | 一套 Python 代码 / 四种调用方式 | One Python app. / Four ways to call it. | 第一行深色，第二行青蓝渐变。两种语言独立断行 |
| 副标题 | FlowLLM 是 reme.app 的参考应用和开发手册。跟着示例开发一个插件，让 CLI、HTTP、MCP 和 Python SDK 共用同一份代码。 | FlowLLM is the reference app and developer guide for reme.app. Build a plugin, then use the same code from CLI, HTTP, MCP or the Python SDK. | 到 FlowDemo 示例再引入 Job 这个名称 |
| 主按钮 | 查看示例 | See example | 滚到当前语言的 `#examples`，默认选中 CLI |
| 次按钮 | 快速开始 | Get started | 直达 [安装与启动](../docs/zh/start/quickstart.md)，跳过概览。顶栏的「快速开始」仍从 [认识 FlowLLM](../docs/zh/index.md) 进入 |
| 右图 | CLI、HTTP、MCP、Python SDK、Agent Skill、Job 与 Step | CLI, HTTP, MCP, Python SDK, Agent Skill, Jobs & steps | 四种入口分别选中对应示例。下方两项直接到 `#skill` 和 `#request`，用不同图标区分功能和接口 |

**视觉。** 保留[原 Logo](../docs/figure/logo.svg) 与 [F 形插图](art.mjs)的识别度。桌面顶栏约 64 px 高，内容最大宽度 1240 px，首屏左右按 48% 和 52% 分配。中文标题约 52–72 px，正文 18–20 px。白色背景，标题用深墨色，交互用蓝色，成功结果用青绿色。光晕只放在插图后，去掉穿过正文的波浪和整屏滚动提示。在 1440 × 900 上首屏下方应能看见 FlowDemo 标题。

**动效。** 细线上的亮点向 F 汇聚，插图下面放暂停按钮。系统要求减少动态效果时默认静止。四个接口标签随示例切换同步高亮。手机先排文案与按钮，再排缩小的 F 和六个入口，保持可点区域至少 44 px。图中文字用真实链接，键盘也能访问。

### 2. 第二屏直接跑通 FlowDemo

```text
                             让 FlowDemo 说声你好
                 先在终端 A 启动服务，再在终端 B 选一种方式调用。

               [ CLI ]       HTTP       MCP       Python SDK

    终端 A  安装并启动                      终端 B  调用 greet
    ─────────────────────────────           ──────────────────────────────
    git clone …                    复制     flowdemo greet name=Flow    复制
    cd flowllm
    pip install -e ./examples               示例结果 · answer
    flowdemo start                 复制     Hello, Flow!

    完整安装指南 ›                          查看接口参数 ›    停止示例 ›
```

- **布局。** 浅灰蓝背景，左侧按安装、启动分成两个独立可复制的代码块，右侧深色终端显示当前调用和结果。首次使用者按从左到右的顺序阅读。已安装者可以直接复制启动命令。草图中的省略号只用于示意。
- **交互。** 切换方式只替换调用相关的内容，焦点留在选中的按钮上。切换到 SDK 时左侧保留安装步骤，启动服务一栏换成进程内运行说明。切回 CLI、HTTP、MCP 后恢复终端 A。手机按操作顺序纵排。
- **示例。** 页面展示可复制的静态命令和标明来源的示例结果。GitHub Pages 无需连接访问者的本地服务。复制按钮只复制当前代码，不包含提示符或结果。停服提示写明回到启动目录执行 `flowdemo daemon stop`。

| 选项 | 示例要展示什么 | 实际从哪里读到问候语 | 对应文档 |
| --- | --- | --- | --- |
| CLI | `flowdemo greet name=Flow` | CLI 直接输出答案 | [安装与启动](../docs/zh/start/quickstart.md) |
| HTTP | 向 `POST /jobs/greet` 发送 `{"name":"Flow"}`，显示完整 curl | 同一 JSON 结构中的 `answer` | [调用接口 · HTTP](../docs/zh/reference/interfaces.md#http) |
| MCP | 连接 `/mcp`，列出工具后调用 `greet` | Python 客户端的 `result.structured_content["answer"]` | [调用接口 · MCP](../docs/zh/reference/interfaces.md#mcp) |
| Python SDK | `async with FlowDemo() as app`，再调用 `app.call` | 进程内的 `result.answer` | [嵌入已有应用](../docs/zh/developers/embedding.md) |

在终端旁补一句「应用对外提供的每个操作叫作一个 Job。这里的 `greet` 负责问候用户。」四个示例都省略 `language`，结果统一为 `Hello, Flow!`。把「改成中文」留给下一屏，读者可以看到参数变化怎样影响结果。

### 3. 第三屏让 Agent 学会调用

**标题**　教 Agent 调用应用 / Give your agent a guide

左侧展示检查服务参数的命令和一句用户请求，右侧给出可手写的 `skills/flowdemo/SKILL.md`。可切换「预览 / Markdown / 调用示例」。复制 Markdown 后将文件保存到 Agent 的技能目录。

```sh
flowdemo help name=greet
```

> 用 FlowDemo 查一下支持哪些语言，然后用中文问候 Flow。

| 读者点选 | 右侧内容 | 验证点 |
| --- | --- | --- |
| 看指南 | `flowdemo greet` 和 `flowdemo languages` 的使用顺序 | 命令和参数以服务公布的 `help` 为准，指南不授予调用权限 |
| 看调用 | 第一步 `flowdemo languages`，第二步 `flowdemo greet name=Flow language=zh` | 依次显示 `["en", "zh"]` 和 `你好，Flow！`，标明是预期调用记录 |
| 看 MCP 对应关系 | `languages` 配 `{}`，`greet` 配 `{"name":"Flow","language":"zh"}` | 默认只发布这两个业务工具。配置前缀后，以工具发现结果为准 |

英文页面的演示问候使用 `language=en`。页面同时给出[编写 Skill](../docs/zh/guide/skill.md)和[接入 Agent](../docs/zh/guide/agents.md)两个入口。示例包含查询、安装和验证步骤。

### 4. 第四屏跟着一次请求看架构

**标题**　这句问候是怎么生成的？ / How does a greeting work?

```text
CLI / HTTP / MCP → HttpService ─┐
                               ├→ Application → greet → GreetStep → Greeter → Hello, Flow!
进程内 Python SDK ──────────────┘                  Job      Step      Component     answer
```

第一步跟随上方接口切换。CLI、HTTP 显示 `POST /jobs/greet`，MCP 显示 `/mcp`，SDK 显示 `app.call`。选中 Job 看 [YAML 里的步骤顺序](../examples/flowdemo/builtin/config/default.yaml)，选中 Step 看 [GreetStep 的输入和执行方法](../examples/flowdemo/core/steps/greetings.py)，选中组件看 `languages` 与 `greet` 如何共用 `Greeter`。选中 SDK 时路径从应用开始。读者可以直接进入[核心概念与架构](../docs/zh/concepts/architecture.md)或[开发第一个应用](../docs/zh/developers/first-app.md)。

下方提供架构、开发和三种扩展示例入口。「边生成边显示」和「每天定时运行」指向[同一篇的不同章节](../docs/zh/concepts/jobs.md)，「重启 Worker 后继续计算」指向[独立任务](../docs/zh/concepts/tasks.md)。用文字标清这些是扩展示例，默认 FlowDemo 只提供问候和查语言两个业务 Job。

### 5. 最后一屏提供完整文档地图

**标题**　接下来想做什么？ / What would you like to do next?

桌面按下表顺序并列五栏，点每栏标题可展开或折叠当前栏，分组名下直接列出每篇链接。手机每个 Tab 折叠成一行，默认展开「快速开始」。页脚提供文档、FlowDemo、README、贡献、GitHub 和许可证入口。原首页末尾重复出现的安装代码移到第二屏，页尾「再看示例」回到 `#examples`。

<a id="tree"></a>

## 二、五个 Tab 的完整目录

每行对应一个可折叠的侧栏分组，按阅读顺序链接到中文源文件。编号用于定位文章，导航只显示标题。

| Tab | Group · 侧栏分组 | 文档顺序 |
| --- | --- | --- |
| [快速开始](../docs/zh/index.md) | 开始使用 · First steps | [01 认识 FlowLLM](../docs/zh/index.md) → [02 安装与启动](../docs/zh/start/quickstart.md) |
| [快速开始](../docs/zh/index.md) | 动手实践 · Hands-on examples | [03 FlowDemo 示例](../examples/README_ZH.md) → [04 体验 Web 页面](../docs/zh/start/web.md) |
| [工作原理](../docs/zh/concepts/architecture.md) | 应用结构 · Application structure | [05 核心概念与架构](../docs/zh/concepts/architecture.md) → [06 Step 与组件](../docs/zh/concepts/steps.md) |
| [工作原理](../docs/zh/concepts/architecture.md) | 执行方式 · Execution | [07 Job 与调度](../docs/zh/concepts/jobs.md) → [08 独立任务](../docs/zh/concepts/tasks.md) |
| [使用手册](../docs/zh/guide/skill.md) | Agent 接入 · Agent integration | [09 编写 Skill](../docs/zh/guide/skill.md) → [10 接入 Agent](../docs/zh/guide/agents.md) |
| [使用手册](../docs/zh/guide/skill.md) | 部署与维护 · Operations | [11 部署与服务管理](../docs/zh/guide/deployment.md) → [12 监控与问题排查](../docs/zh/guide/troubleshooting.md) |
| [开发者](../docs/zh/developers/first-app.md) | 开发与扩展 · Build and extend | [13 开发第一个应用](../docs/zh/developers/first-app.md) → [14 嵌入已有应用](../docs/zh/developers/embedding.md) → [15 插件开发](../docs/zh/developers/plugins.md) |
| [开发者](../docs/zh/developers/first-app.md) | 开源项目 · Open source | [16 项目 README](../README_ZH.md) → [17 开发与贡献](../CONTRIBUTING_ZH.md) |
| [API 参考](../docs/zh/reference/interfaces.md) | 请求与响应 · Requests and responses | [18 调用接口](../docs/zh/reference/interfaces.md) |
| [API 参考](../docs/zh/reference/interfaces.md) | 配置与命令 · Settings and jobs | [19 配置参考](../docs/zh/reference/configuration.md) → [20 内置 Job 与参数](../docs/zh/reference/builtin-jobs.md) |

**内容维护**　每篇文章只在对应的中英文源文件中维护，页面目标、示例和说明随正文一起更新。修改目录时先检查[导航表](navigation.mjs)、[中文文档首页](../docs/zh/index.md)和[英文文档首页](../docs/en/index.md)，再更新本页的导航说明。站点测试还会把应用与插件示例同实际 Python 源码、YAML 配置和包元数据比对。

<a id="reader"></a>

## 三、文档页与导航交互

### 桌面端

```text
FlowLLM    搜索文档       快速开始    工作原理    使用手册    开发者    API 参考      语言  主题  GitHub
                                   ━━━━━━━
应用结构                 ⌄  │  工作原理 › 执行方式                     │  本页目录
  核心概念与架构            │                                         │  一次返回还是逐段返回
  Step 与组件               │  Job 与调度                              │  边生成边显示
─────────────────────────   │                                         │  每天定时运行
执行方式                 ⌄  │  一个 Job 可以手动调用，也可以由定时器触发。│  检查和控制执行
  ▸ Job 与调度              │                                         │
  独立任务                  │  [应用示意图]                            │  查看源码 ↗
                            │  [正文、可复制代码、预期结果]              │
                            │  上一篇  Step 与组件       下一篇  独立任务 │
```

| 位置 | 规则 |
| --- | --- |
| 顶栏 | Logo 始终回到当前语言首页。选中的 Tab 用蓝字、下划线和可访问状态共同标记。首页没有选中的文档 Tab。点击 Tab 打开其第一篇 |
| 左侧 | 桌面宽约 236–304 px，浅灰底延伸到屏幕左边。只显示当前 Tab 的两个分组，默认均展开，可独立折叠。当前文章浅蓝底，切换文章时保证所在组可见 |
| 中间 | 先显示「Tab › 分组」，再显示标题、用途、正文和延伸阅读。普通正文控制行长，接口表格和架构图可以利用剩余宽度。代码块有语言和复制按钮 |
| 右侧 | 宽约 198–258 px。列出 H2、H3，随滚动标记当前章节。长 API 页的 H3 缩进显示，跳转后标题避开固定顶栏。源码链接回到实际维护的文件 |
| 搜索 | 首页搜索当前语言全部文章。文档页优先展示当前 Tab 的结果，勾选范围后只查当前 Tab。回车直达命中小节。命中折叠示例时，展开该示例和外层说明 |
| 翻页 | 按分组顺序连续阅读，可从一个分组进入下一个。首篇无上一篇，末篇无下一篇。跨 Tab 推荐用正文链接给出具体用途 |
| 语言 | 英中互切回到同一篇。章节有明确对应关系时保留章节定位，无法匹配时回到文章标题。继续支持浅色和深色 |

### 窄屏与键盘

- 中等宽度先收窄搜索框，随后把右侧目录收进「本页目录」。窄屏仅保留 Logo、搜索、语言、主题、菜单按钮。
- 菜单上半部列五个 Tab，下半部展示当前 Tab 的分组与文章。选中文章后关闭菜单。按 Esc 关闭并把焦点还给触发按钮。
- Tab、折叠分组、示例切换、暂停动画和复制按钮都能用键盘操作。正文代码与宽表在自身区域内滚动，页面不产生横向滚动。
- 同一篇文章在 GitHub 直接打开时，仍保留双语互链、完整命令、图片、预期结果和后续文档，不依赖网站脚本。

<a id="delivery"></a>

## 四、文件、网址与验收

### 1. 目录直接决定网址

[导航表](navigation.mjs)中的 Tab 标识对应目录名，文章键对应文件名。页面只有一个正式网址，展示名和分组调整不改变网址。站点挂在 `/flowllm/` 下，英文为根路径，中文增加 `zh/`。构建只产出这套结构。之前的编号目录和独立镜像页网址没有跳转或别名。

| 模块 | 源文件 | 英文网址（相对项目根） | 中文网址（相对项目根） |
| --- | --- | --- | --- |
| 首页 | [首页模板](landing.mjs) | `./` | `zh/` |
| 文章 | `docs/{en,zh}/<tab>/<key>.md` | `concepts/jobs/` 等 | `zh/concepts/jobs/` 等 |
| 认识 FlowLLM | `docs/{en,zh}/index.md` | `start/overview/` | `zh/start/overview/` |
| FlowDemo 示例 | `examples/README{,_ZH}.md` | `start/flowdemo/` | `zh/start/flowdemo/` |
| 项目 README | `README{,_ZH}.md` | `developers/readme/` | `zh/developers/readme/` |
| 贡献指南 | `CONTRIBUTING{,_ZH}.md` | `developers/contributing/` | `zh/developers/contributing/` |

在 GitHub 阅读时，文档之间用相对路径，根 README 的官网链接使用完整地址。[构建脚本](build.mjs)根据源文件和发布地址生成相对链接，检查文档归属、中英互链、示例标记和章节锚点。站点、项目包、问题模板与拉取请求模板应一起更新。

### 2. 同一个例子在不同页面讲到哪里

| 主题 | 主文档负责讲完整 | 其他页面保留什么 |
| --- | --- | --- |
| 安装和第一次成功调用 | 02 安装与启动 | 首页保留可复制三步。03 和项目 README 保留独立运行所需的最短命令。其他文章给前置条件和链接 |
| 四种接口 | 18 调用接口 | 首页提供切换，03 用换语言做练习，05 画调用路径，14 解释宿主生命周期。参数表和错误码集中在 18 |
| Skill 与 Agent | 09 讲编写和内容，10 讲接入与核对 | 首页只演示一个请求。配置项回到 19，原始工具名和 MCP 前缀的规则回到 18 |
| Web 页面 | 04 讲操作，19 讲配置 | 11 说明令牌和服务部署，18 保留浏览器请求格式。四种接口的示例仍按 CLI、HTTP、MCP、SDK 排列 |
| 调度和独立任务 | 07 讲触发方式，08 讲独立计算 | 12 按症状查错，20 查具体管理动作。首页只放三个场景入口 |

### 3. 哪些内容只维护一份

| 信息 | 维护位置 | 使用方 |
| --- | --- | --- |
| Tab、分组、文章键、顺序、双语短标题 | [导航表](navigation.mjs) | 顶栏、侧栏、首页文档地图、手机菜单、翻页、搜索范围。测试对照两份文档总览 |
| 示例安装、启动、调用 | [快速开始](../docs/zh/start/quickstart.md) 的 `setup`、`start`、`run` 标记 | 首页终端 A 和 CLI 示例 |
| HTTP、MCP、SDK、返回值 | [调用接口](../docs/zh/reference/interfaces.md) 的 `http`、`mcp`、`sdk`、`response` | 接口切换与预期结果 |
| Skill 与参数检查 | [手写指南](../docs/zh/guide/skill.md) 的 `inspect`、`excerpt` | 首页预览与 Markdown 两个视图 |
| Agent 示例命令 | [接入 Agent](../docs/zh/guide/agents.md) 的 `agent` | 先查语言，再按所在页面的语言发送问候 |
| Step 源码、应用配置 | [README](../README_ZH.md) 的 `tool`，对照[示例源码](../examples/flowdemo/core/steps/greetings.py)与[配置](../examples/flowdemo/builtin/config/default.yaml) | 架构分镜。请求路径与 Job 名取自同一示例 |
| 原文与翻译 | [中文](../docs/zh/index.md)、[英文](../docs/en/index.md) 对应 Markdown 和仓库三组镜像文件 | 正文、页内目录、站内搜索和源码链接 |

保留现有静态构建和 GitHub Pages 工作流。[构建脚本](build.mjs)负责校验与生成，[页面模板](pages.mjs)负责导航与阅读布局，[首页模板](landing.mjs)和[插图](art.mjs)负责产品展示。样式沿用 [全站](assets/base.css)、[首页](assets/landing.css)、[正文](assets/docs.css) 三个文件的分工。

### 4. 本地检查

在仓库根目录执行以下命令，详见[贡献指南](../CONTRIBUTING_ZH.md)。

```sh
npm ci --prefix website --ignore-scripts
npm run build --prefix website
npm test --prefix website
python -m http.server 4178 --bind 127.0.0.1 --directory website/dist
```

| 验收项 | 通过标准 |
| --- | --- |
| 目录与链接 | [自动测试](tests/site.test.mjs)覆盖两种语言共 42 页。每种语言 1 个首页、5 个 Tab、10 个分组、20 篇正文。手机菜单、桌面目录、首页目录、README、文档总览和搜索收录一致 |
| 首页 | 四个接口入口同时切换命令和请求第一步。SDK 解释进程内调用。Skill 有预览、Markdown 和调用示例。所有复制按钮只复制代码 |
| 阅读 | 点击 Tab 打开首篇，折叠分组、切语言、用快捷键搜索并跳至目标章节。相邻文章不跨 Tab |
| 布局 | 375、768、1024、1440、1713 px 检查中英、明暗主题、减少动态效果。左栏贴边，正文最大 1000 px。小屏表格与长代码可独立滚动 |
| 功能 | 隔离环境安装本地包，运行两终端示例。四种调用均返回 `Hello, Flow!`，验证中英文 Skill。Web 页面与 CLI 都能得到 `你好，Lin！`，最后分别停止两套示例服务 |
