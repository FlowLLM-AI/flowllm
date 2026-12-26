# FlowLLM 官网与文档重构方案

**站点设计与维护**　[首页分镜](#home) · [完整目录](#tree) · [逐篇大纲](#start) · [页面交互](#reader) · [文件、网址与验收](#delivery)

产品首页独立于文档，顶栏有 **5 个 Tab，10 个分组，20 篇文档**。中英文结构相同。每种语言沿用现有 19 篇，新增 1 篇「体验 Web 页面」。首页由左上角 FlowLLM Logo 打开，单独计算。

首页只用一个例子讲清楚 FlowLLM。开发者写好一次 `greet`，终端、HTTP 客户端、MCP 工具和 Python 程序都能调用。再用同一个应用生成 `SKILL.md`，让 Agent 知道自己可以调用哪些命令、需要传什么参数。

| 顶栏顺序 | 用户打开它想解决什么问题 | 左侧分组 | 篇数 | 默认打开 |
| --- | --- | --- | ---: | --- |
| [快速开始](#start) · Get started | 我能用它做什么，怎样试一次？ | 开始使用、动手实践 | 4 | 认识 FlowLLM |
| [工作原理](#principles) · How it works | 一次调用怎么执行，工作交给谁？ | 应用结构、执行方式 | 4 | 核心概念与架构 |
| [使用手册](#guide) · User guide | 怎样给 Agent 使用，怎样让服务稳定运行？ | Agent 接入、部署与维护 | 4 | 自动生成 Skill |
| [开发者](#developers) · Developers | 怎样写应用、接入已有系统或贡献代码？ | 开发与扩展、开源项目 | 5 | 开发第一个应用 |
| [API 参考](#reference) · API reference | 参数怎么填、权限怎么配、错误在哪看？ | 请求与响应、配置与命令 | 3 | 调用接口 |

### 设计依据

首页和目录参考了 [ReMe](https://github.com/agentscope-ai/ReMe) 的文档设计。FlowLLM 的导航按读者要完成的任务组织，具体顺序见[导航表](navigation.mjs)，页面由[首页模板](landing.mjs)、[构建脚本](build.mjs)和[文档模板](pages.mjs)生成。

| ReMe 的设计 | FlowLLM 的取舍 |
| --- | --- |
| `docs/.vitepress/theme/HomePage.vue` 用产品主张、可点能力图、连续示例、下一步串起首页 | 保留 FlowLLM 的渐变 F 和分层插图。把安装、启动、调用移到同一屏，缩短从看到首页到跑通示例的距离 |
| `docs/.vitepress/routes.mjs` 与双语词典定义 Tab、分组和顺序。快速开始分「开始使用、动手实践」，工作原理分整体架构、基础设施、索引和上下文 | 前两栏沿用这种读者顺序，内容换为 FlowDemo、应用结构和执行方式 |
| 使用手册按接入、操作、配置、维护分组。开发者按开发、扩展、验证、示例、开源项目分组 | 日常使用、应用开发和参数查询各有入口。接口、配置和内置 Job 三篇长文单设 API 参考 |
| 提示词按智能体、技能、工具浏览。评测与研究按论文、任务与性能分组。博客从文章列表进入 | FlowLLM 已有的 Skill 生成和工具参数分别进入使用手册与 API 参考。首版不设缺少独立内容的提示词、评测与研究、博客栏目 |
| `github-pages/DESIGN.md` 与 `DOCS_DISCUSSION.md` 记录首页、导航和逐页目标 | 下面把站点目录、正文分工、源文件和可检查的结果放在同一份方案中 |

<a id="home"></a>

## 一、首页怎么设计

首页按五个问题展开。第一次访问时可以一直往下读，已有明确目标的读者可以从顶栏或首屏插图直达。

| 顺序 | 读者的问题 | 主操作 | 页面位置 |
| --- | --- | --- | --- |
| 1 | 同一份代码能用在哪？ | 选择一种调用方式 | 英文根页或中文 `zh/` |
| 2 | 我怎样亲手试一次？ | 复制安装、启动、调用命令 | `#examples` |
| 3 | Agent 怎么知道有哪些命令？ | 看生成的 Skill 和调用记录 | `#skill` |
| 4 | 如何换成自己的业务？ | 看请求经过的类和配置 | `#request` |
| 5 | 下一篇读什么？ | 按五个栏目选择文章 | `#docs` |

### 1. 首屏先让人看懂产品

```text
[渐变 F  FlowLLM]   [搜索文档   ⌘ K]       快速开始   工作原理   使用手册   开发者   API 参考    语言   主题   GitHub
─────────────────────────────────────────────────────────────────────────────────────────────────────
       FlowLLM   v0.4.6                                        CLI             HTTP
                                                                 ╲             ╱
       一套 Python 代码
       四种调用方式                                 MCP ────── [分层的 F] ────── Python SDK

       CLI、HTTP、MCP 和 Python SDK 共用一套实现。            ╱             ╲
       自动生成 Skill，让 AI Agent 知道怎么调用。      Agent Skill       Job 与 Step

       [ 查看示例 ↓ ]   快速开始 ›
       Python 3.11+   ·   Linux / macOS
─────────────────────────────────────────────────────────────────────────────────────────────────────
                                          FlowDemo
                                    让 FlowDemo 说声你好
```

| 元素 | 中文文案 | 英文文案 | 行为 |
| --- | --- | --- | --- |
| 产品名 | FlowLLM v0.4.6 | FlowLLM v0.4.6 | 版本号取自[版本文件](../flowllm/_version.py)，Python 要求取自[包元数据](../pyproject.toml) |
| 两行标题 | 一套 Python 代码 / 四种调用方式 | One Python app. / Four ways to call it. | 第一行深色，第二行青蓝渐变。两种语言独立断行 |
| 副标题 | CLI、HTTP、MCP 和 Python SDK 共用一套实现。自动生成 Skill，让 AI Agent 知道怎么调用。 | Use the same Python code from the CLI, HTTP, MCP or Python SDK. Generate a guide to the commands your AI agent can use. | 到 FlowDemo 示例再引入 Job 这个名称 |
| 主按钮 | 查看示例 | See example | 滚到当前语言的 `#examples`，默认选中 CLI |
| 次按钮 | 快速开始 | Get started | 直达 [安装与启动](#doc-02)，跳过概览。顶栏的「快速开始」仍从 [认识 FlowLLM](#doc-01) 进入 |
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
    pip install -e . -e ./flowdemo          示例结果 · answer
    flowdemo start                 复制     Hello, Flow!

    完整安装指南 ›                          查看接口参数 ›    停止示例 ›
```

- **布局。** 浅灰蓝背景，左侧按安装、启动分成两个独立可复制的代码块，右侧深色终端显示当前调用和结果。首次使用者按从左到右的顺序阅读。已安装者可以直接复制启动命令。草图中的省略号只用于示意。
- **交互。** 切换方式只替换调用相关的内容，焦点留在选中的按钮上。切换到 SDK 时左侧保留安装步骤，启动服务一栏换成进程内运行说明。切回 CLI、HTTP、MCP 后恢复终端 A。手机按操作顺序纵排。
- **示例。** 页面展示可复制的静态命令和标明来源的示例结果。GitHub Pages 无需连接访问者的本地服务。复制按钮只复制当前代码，不包含提示符或结果。停服提示写明回到启动目录执行 `flowdemo daemon stop`。

| 选项 | 示例要展示什么 | 实际从哪里读到问候语 | 对应文档 |
| --- | --- | --- | --- |
| CLI | `flowdemo greet name=Flow` | JSON 中的 `answer` | [安装与启动](#doc-02) |
| HTTP | 向 `POST /jobs/greet` 发送 `{"name":"Flow"}`，显示完整 curl | 同一 JSON 结构中的 `answer` | [调用接口 · HTTP](../docs/zh/reference/interfaces.md#http) |
| MCP | 连接 `/mcp`，列出工具后调用 `greet` | Python 客户端的 `result.structured_content["answer"]` | [调用接口 · MCP](../docs/zh/reference/interfaces.md#mcp) |
| Python SDK | `async with FlowDemo() as app`，再调用 `app.call` | 进程内的 `result.answer` | [嵌入已有应用](#doc-14) |

在终端旁补一句「应用对外提供的每个操作叫作一个 Job。这里的 `greet` 负责问候用户。」四个示例都省略 `language`，结果统一为 `Hello, Flow!`。把「改成中文」留给下一屏，读者可以看到参数变化怎样影响结果。

### 3. 第三屏让 Agent 学会调用

**标题**　教 Agent 调用应用 / Give your agent a guide

左侧展示用运行中服务生成指南的命令和一句用户请求，右侧是 `skills/flowdemo/SKILL.md` 的节选。可切换「预览 / Markdown / 调用示例」。只给当前片段提供「复制代码」，完整文件由命令导出。

```sh
flowdemo build_skill language=zh --output skills/flowdemo/SKILL.md
```

> 用 FlowDemo 查一下支持哪些语言，然后用中文问候 Flow。

| 读者点选 | 右侧内容 | 验证点 |
| --- | --- | --- |
| 看指南 | `flowdemo greet` 的参数表与 `flowdemo languages` 说明 | 远程指南按当前身份过滤。生成说明不会授予更多权限 |
| 看调用 | 第一步 `flowdemo languages`，第二步 `flowdemo greet name=Flow language=zh` | 依次显示 `["en", "zh"]` 和 `你好，Flow！`，标明是预期调用记录 |
| 看 MCP 对应关系 | `languages` 配 `{}`，`greet` 配 `{"name":"Flow","language":"zh"}` | 默认只发布这两个业务工具。配置前缀后，以工具发现结果为准 |

英文页面的生成命令和演示问候都使用 `language=en`。生成指南的语言和问候语的语言分别控制。页面同时给出[自动生成 Skill](#doc-09)和[接入 Agent](#doc-10)两个入口。这里讲清楚如何生成、加载和验证，模板参数留给正文。

### 4. 第四屏跟着一次请求看架构

**标题**　这句问候是怎么生成的？ / How does a greeting work?

```text
CLI / HTTP / MCP → HttpService ─┐
                               ├→ Application → greet → GreetStep → Greeter → Hello, Flow!
进程内 Python SDK ──────────────┘                  Job      Step      Component     answer
```

第一步跟随上方接口切换。CLI、HTTP 显示 `POST /jobs/greet`，MCP 显示 `/mcp`，SDK 显示 `app.call`。选中 Job 看 [YAML 里的步骤顺序](../flowdemo/flowdemo/default.yaml)，选中 Step 看 [GreetStep 的输入和执行方法](../flowdemo/flowdemo/greetings.py)，选中组件看 `languages` 与 `greet` 如何共用 `Greeter`。选中 SDK 时路径从应用开始。读者可以直接进入[核心概念与架构](#doc-05)或[开发第一个应用](#doc-13)。

下方提供架构、开发和三种扩展示例入口。「边生成边显示」和「每天定时运行」指向[同一篇的不同章节](#doc-07)，「重启 Worker 后继续计算」指向[独立任务](#doc-08)。用文字标清这些是扩展示例，默认 FlowDemo 只提供问候和查语言两个业务 Job。

### 5. 最后一屏提供完整文档地图

**标题**　接下来想做什么？ / What would you like to do next?

桌面按下表顺序并列五栏，点每栏标题可展开或折叠当前栏，分组名下直接列出每篇链接。手机每个 Tab 折叠成一行，默认展开「快速开始」。页脚提供文档、FlowDemo、README、贡献、GitHub 和许可证入口。原首页末尾重复出现的安装代码移到第二屏，页尾「再看示例」回到 `#examples`。

<a id="tree"></a>

## 二、五个 Tab 的完整目录

每行是一个可收起的侧栏分组。文档从左到右排列，点击名称可跳到本方案中的逐篇大纲。编号只用于这份大纲，导航仅显示标题。

| Tab | Group · 侧栏分组 | 文档顺序 |
| --- | --- | --- |
| [快速开始](#start) | 开始使用 · First steps | [01 认识 FlowLLM](#doc-01) → [02 安装与启动](#doc-02) |
| [快速开始](#start) | 动手实践 · Hands-on examples | [03 FlowDemo 示例](#doc-03) → [04 体验 Web 页面](#doc-04) |
| [工作原理](#principles) | 应用结构 · Application structure | [05 核心概念与架构](#doc-05) → [06 Step 与组件](#doc-06) |
| [工作原理](#principles) | 执行方式 · Execution | [07 Job 与调度](#doc-07) → [08 独立任务](#doc-08) |
| [使用手册](#guide) | Agent 接入 · Agent integration | [09 自动生成 Skill](#doc-09) → [10 接入 Agent](#doc-10) |
| [使用手册](#guide) | 部署与维护 · Operations | [11 部署与服务管理](#doc-11) → [12 监控与问题排查](#doc-12) |
| [开发者](#developers) | 开发与扩展 · Build and extend | [13 开发第一个应用](#doc-13) → [14 嵌入已有应用](#doc-14) → [15 插件开发](#doc-15) |
| [开发者](#developers) | 开源项目 · Open source | [16 项目 README](#doc-16) → [17 开发与贡献](#doc-17) |
| [API 参考](#reference) | 请求与响应 · Requests and responses | [18 调用接口](#doc-18) |
| [API 参考](#reference) | 配置与命令 · Settings and jobs | [19 配置参考](#doc-19) → [20 内置 Job 与参数](#doc-20) |

**怎么读大纲**　每条编号项说明一段内容的写作目标和示例。页内目录由原文标题生成。每篇都有中英文源文件链接，普通路径相对 `docs/zh/` 或 `docs/en/`，项目 README、FlowDemo 和贡献指南直接引用仓库原文。延伸阅读可以跨 Tab，页底的上一篇、下一篇只在当前 Tab 内移动。

<a id="start"></a>

## 三、快速开始 · Get started

让第一次接触 FlowLLM 的人跑通一次调用，再选终端或浏览器继续尝试。初次阅读只需要 01 和 02。

### 开始使用 · First steps

<a id="doc-01"></a>

#### 01　认识 FlowLLM · Meet FlowLLM

[中文](../docs/zh/index.md) · [English](../docs/en/index.md) · `index.md`　｜　**改写文档总览**

读者还没有安装环境。先用问候故事解释 FlowLLM、FlowDemo 和 Job 的关系。

1. **一次开发，四种调用**　从用户想打招呼讲起。用[现有总览图](../docs/figure/flowllm-design-animated.svg)展示四种入口和生成的指南。
2. **FlowLLM 和 FlowDemo 分别做什么**　框架负责运行和发布，示例应用定义 `languages` 与 `greet`。说明 `flowllm start` 和 `flowdemo start` 启动的内容。
3. **从哪里开始**　给出第一次运行、给 Agent 使用、写自己的应用、维护服务四条路径，各指向一篇起始文章。
4. **全部文档**　保留原文档索引的用途，按五个 Tab 排列文档名和一句用途。在 GitHub 阅读时仍能用相对链接打开正文。

**读完可验证**　读者能选对启动命令，知道想体验问候时应安装 FlowDemo。

**延伸阅读**　[安装与启动](#doc-02)

<a id="doc-02"></a>

#### 02　安装与启动 · Install and run

[中文](../docs/zh/start/quickstart.md) · [English](../docs/en/start/quickstart.md) · `start/quickstart.md`　｜　**精简现有《快速开始》首读路径**

把第一条成功结果放在所有可选配置之前。保留三个主步骤和既有示例标记。

1. **安装 FlowLLM 和 FlowDemo**　说明 Linux 或 macOS、Python 3.11+、两个终端共用环境。提供克隆仓库、进入目录、安装两个包的可复制命令。
2. **终端 A 启动服务**　运行 `flowdemo start`，标出默认地址、工作区和保持终端运行的原因。端口冲突只给一个替代命令。
3. **终端 B 调用 greet**　运行 `flowdemo greet name=Flow`，指出 `answer` 和 `success`。用同一启动目录下的 `daemon status` 和 `daemon stop` 收尾。

**读完可验证**　第一次按顺序执行三个代码块就能看到 `Hello, Flow!`。虚拟环境、换端口、令牌和多实例示例放在可展开的补充说明中。

**延伸阅读**　[FlowDemo 示例](#doc-03) 或 [体验 Web 页面](#doc-04)

### 动手实践 · Hands-on examples

<a id="doc-03"></a>

#### 03　FlowDemo 示例 · FlowDemo example

[中文](../flowdemo/README_ZH.md) · [English](../flowdemo/README.md) · `flowdemo/README_ZH.md`　｜　**复用示例包 README**

把刚才的固定问候变成一次有输入、有选择的调用，保留这份 README 独立阅读的能力。

1. **示例里有哪些文件**　用[应用入口](../flowdemo/flowdemo/__init__.py)、[问候实现](../flowdemo/flowdemo/greetings.py)和[配置文件](../flowdemo/flowdemo/default.yaml)解释两个 Job 的来源。
2. **从仓库根目录运行**　保留最小安装与双终端示例。安装选项和鉴权仅链接到对应指南。
3. **先查语言，再问候**　调用 `flowdemo languages`，从列表中选 `zh`，给 `greet` 同时传入 `name` 和 `language`。
4. **换一个客户端**　按 CLI、HTTP、MCP、Python SDK 给出相同输入，突出每种客户端从哪里取值。
5. **继续试用**　给出生成 Skill、打开 Web 示例、检查配置和停服入口。

**读完可验证**　中文示例能从 `["en", "zh"]` 选出 `zh`，再得到 `你好，Flow！`。英文示例保留英文输入和结果。

**延伸阅读**　[接入 Agent](#doc-10) 或 [开发第一个应用](#doc-13)

<a id="doc-04"></a>

#### 04　体验 Web 页面 · Try the web page

[中文](../docs/zh/start/web.md) · [English](../docs/en/start/web.md) · `start/web.md`，取材于[页面](../flowdemo/flowdemo/static/index.html)和[接口说明](../docs/zh/reference/interfaces.md#同端口提供页面)　｜　**新增双语实操**

把目前散在接口和配置页末尾的 Web 示例串起来。读者不需要先写前端。

1. **启动带页面的示例**　安装后运行 `flowdemo start workspace.root=.flowdemo-web service.port=8091 service.web.enabled=true service.web.auth.type=anonymous`。说明示例仅限本机。
2. **在浏览器问候 Lin**　打开 `http://127.0.0.1:8091/`，把名字改为 Lin，选择中文，点 Greet。换名字可避免把初始标题误当作调用结果。
3. **用 CLI 核对同一个 Job**　运行 `FLOWLLM_URL=http://127.0.0.1:8091 flowdemo greet name=Lin language=zh`。对照页面的 `/api/greet` 和 CLI 的 `/jobs/greet`。
4. **查看权限并停止**　用[页面脚本](../flowdemo/flowdemo/static/assets/demo.js)和 `viewer` 角色解释页面来源。在启动目录运行 `flowdemo daemon stop workspace.root=.flowdemo-web`。

**读完可验证**　页面更新为 `你好，Lin！`，CLI 的 `answer` 相同。文中分别标出 Web 登录和服务凭证的作用范围。

**延伸阅读**　[部署与服务管理](#doc-11) 或 [调用接口](#doc-18)

<a id="principles"></a>

## 四、工作原理 · How it works

用一条请求讲清楚谁执行、谁共享资源、谁负责定时或独立运行。每篇先解释一个选择，再给能复现的代码。

### 应用结构 · Application structure

<a id="doc-05"></a>

#### 05　核心概念与架构 · Core concepts and architecture

[中文](../docs/zh/concepts/architecture.md) · [English](../docs/en/concepts/architecture.md) · `concepts/architecture.md`　｜　**重排**

读者已经见过问候结果，需要理解请求从哪里进入、流经哪些对象。

1. **从入口到响应**　配[架构图](../docs/figure/architecture.svg)。远程 CLI 经过 HTTP，MCP 挂载在同一服务，进程内 SDK 直接调用应用。
2. **谁负责哪一步**　按 Service、Application、Job、Step、Component、Response 对照 `greet` 的类名、配置和字段。
3. **应用怎样装配**　从模块导出、注册与配置合并讲到依赖检查、启动顺序和逆序关闭。链接[应用实现](../flowllm/core/application.py)。
4. **选择运行方式**　比较常驻服务、单次运行、宿主嵌入、独立计算。列出端口、调度器和生命周期由谁负责。

**读完可验证**　读者能画出服务调用与进程内调用在哪里汇合，并找到 `answer` 的赋值位置。

**延伸阅读**　[Step 与组件](#doc-06)

<a id="doc-06"></a>

#### 06　Step 与组件 · Steps and components

[中文](../docs/zh/concepts/steps.md) · [English](../docs/en/concepts/steps.md) · `concepts/steps.md`　｜　**补充概念引导**

用两次同时发生的问候解释哪些对象可共享，哪些数据必须各自保存。

1. **每次调用与共享资源**　对照 `GreetStep`、`LanguagesStep` 声明的 `Ref(Greeter)` 和 YAML 的 `refs`，指出共享实例 `default`。
2. **让两个 Step 传递数据**　保留 [Normalize → Welcome 图](../docs/figure/steps.svg)。示例增加 `welcome` 后显式开放该 Job，再执行 `flowdemo welcome name=ada`。
3. **输入、上下文和输出**　展示模型与 YAML 参数两种声明，区分 `ctx.request`、`ctx.arguments`、`ctx.values`、`ctx.response.answer`。补充校验失败与中途停止。
4. **组件依赖与生命周期**　用 `Reporter` 依赖 `Greeter` 展示配置、依赖环检查、按需获取和关闭顺序。

**读完可验证**　Ada 和 Lin 各自得到自己的问候，共用的组件不保存上一个请求的姓名。

**延伸阅读**　[Job 与调度](#doc-07)

### 执行方式 · Execution

<a id="doc-07"></a>

#### 07　Job 与调度 · Jobs and scheduling

[中文](../docs/zh/concepts/jobs.md) · [English](../docs/en/concepts/jobs.md) · `concepts/jobs.md`　｜　**重排**

分开讲「一次调用怎样返回」和「何时再次执行」。

1. **一次返回还是逐段返回**　用同一个 `Say` Step 对照 `json` 和 `stream`，保留 `messages.py`、`chat.py` 两个完整文件。
2. **边生成边显示**　对照 `ctx.emit()`、`app.stream()` 与 HTTP SSE，说明结束事件、异常和提前结束消费。
3. **每天定时运行**　用 `schedules` 给已有 JSON Job 加固定间隔和 Cron 两个定时器，标明时区、初始化、重叠和错过触发时的行为。
4. **检查和控制执行**　用 `manage_jobs action=get` 查看 `schedules`。区分暂停该 Job 的定时器、取消某次执行和继续手动调用。

**读完可验证**　一次返回 `Hello Flow`，流式示例得到两段数据和结束事件。调度示例能查到每个定时器的状态。

**延伸阅读**　[独立任务](#doc-08) 或 [管理动作参数](#doc-20)

<a id="doc-08"></a>

#### 08　独立任务 · Independent tasks

[中文](../docs/zh/concepts/tasks.md) · [English](../docs/en/concepts/tasks.md) · `concepts/tasks.md`　｜　**明确适用场景**

需要先拿到 ID，再让长计算独立于服务 Worker 继续执行时，使用 Task。普通请求和定时调用继续用 Job。

1. **提交一个计数任务**　使用[测试示例应用](../tests/integration/sample_app.py)里的 `Counter`，明确所需的工作区、授权及命令名。展示提交、查询进度、读取结果。
2. **编写任务类型**　介绍 `BaseTask`、输入模型、CPU/GPU 需求、进度、取消检查和任务目录。
3. **由业务 Step 提交**　使用 `ctx.tasks.submit()`，说明任务白名单、调用身份、`request_key` 以及可选的业务结果确认。
4. **遇到中断怎么办**　结合[生命周期图](../docs/figure/task-lifecycle.svg)分清断线重发、失败重试、停止、清理、Worker 重启和 Daemon 异常退出。

**读完可验证**　按同一 ID 观察进度，用[真实重启测试](../tests/integration/test_restart.py)核对 Worker 已换、任务 PID 未变。机器重启后的结果需另行核实。

**延伸阅读**　[部署与服务管理](#doc-11) 或 [manage_task](#doc-20)

<a id="guide"></a>

## 五、使用手册 · User guide

面向已经有应用的人。按“把能力交给 Agent”和“维护运行中的服务”分组。遇到运行问题可以直接从第二组开始。

### Agent 接入 · Agent integration

<a id="doc-09"></a>

#### 09　自动生成 Skill · Generate an agent skill

[中文](../docs/zh/guide/skill.md) · [English](../docs/en/guide/skill.md) · `guide/skill.md`　｜　**从快速入门移入**

解释从哪个应用、以谁的身份生成什么文件。以服务生成的指南为主例。

1. **从运行中的服务导出**　运行 `flowdemo build_skill language=zh --output skills/flowdemo/SKILL.md`。指出 `--output` 在客户端保存，`language` 控制指南语言。
2. **读懂生成文件**　先看 CLI 命令和参数表，再看 MCP 对应关系。用 `greet` 和 `languages` 示范。说明 `—` 代表远程指南省略值。
3. **内容与权限来自哪里**　对照 Job 说明、请求模型、[模板](../flowllm/builtin/skill/SKILL.md.tmpl)和[生成器](../flowllm/steps/system/build_skill.py)。比较远程授权结果与本地配置中的示例和默认值。
4. **更新与分发**　说明应用、角色、语言、MCP 前缀改变后如何重新生成。受管任务的指南从服务获取，修复当前中英文段落中的残句。

**读完可验证**　使用默认 FlowDemo 服务时，节选匹配实际生成文件。被限制的命令不出现在相应身份的指南中，文件不含访问令牌。

**延伸阅读**　[接入 Agent](#doc-10)

<a id="doc-10"></a>

#### 10　接入 Agent · Connect an agent

[中文](../docs/zh/guide/agents.md) · [English](../docs/en/guide/agents.md) · `guide/agents.md`　｜　**从快速入门移入**

给已经有服务和指南的人一套可以照做的接入步骤。

1. **让 Agent 找到指南**　将 `skills/flowdemo/` 放进所用 Agent 的技能目录并重新加载。解释可见的名称、描述与按需读取的正文。
2. **让 Agent 使用 CLI**　在实际执行环境检查命令路径、服务地址和凭证。先手动运行两条命令确认服务可达。
3. **让 Agent 使用 MCP**　说明已有 MCP 客户端如何配置 Streamable HTTP、地址、凭证与工具刷新。工具名遵循实际前缀。
4. **核对一次真实调用**　用首页的自然语言请求，检查工具记录里的先后顺序、参数和返回值。按未加载、只看到系统工具、参数失败分别排查。

**读完可验证**　在调用记录中看到 `languages` 查询和 `greet` 调用，能核对所用名称、语言和问候结果。只出现一句自然语言回复时继续查工具记录。

**延伸阅读**　[监控与问题排查](#doc-12) 或 [调用接口](#doc-18)

### 部署与维护 · Operations

<a id="doc-11"></a>

#### 11　部署与服务管理 · Deployment and service management

[中文](../docs/zh/guide/deployment.md) · [English](../docs/en/guide/deployment.md) · `guide/deployment.md`　｜　**合并到使用手册**

读者要把本机示例切换为一套可管理的服务。用两个终端把服务端和调用端的设置分开。

1. **选择命令、实例和端口**　区分 `flowdemo` 与 `flowllm`，解释工作区、实例、状态目录、自定义端口和客户端根地址。
2. **启动前检查**　展示 `config check` 与 `config explain`。用[进程图](../docs/figure/runtime.svg)说明 Daemon、Worker 和任务进程的关系。
3. **配置访问权限**　按本机试用、服务令牌、具名角色和 Web 登录展开。明确每个示例开放哪些 Job、动作和目标。
4. **排空、恢复与重启**　对照 `alive`、`ready` 和 `worker_id`。区分重读环境文件与更改 YAML 后重新启动整个服务。
5. **HTTP 不可用时**　用同一工作区的 `daemon status`、`restart`、`stop` 处理。交代停服前如何检查正在执行的独立任务。

**读完可验证**　读者能确认请求到了目标实例，恢复后服务就绪，重启后可验证 Worker 身份已改变。

**延伸阅读**　[监控与问题排查](#doc-12)

<a id="doc-12"></a>

#### 12　监控与问题排查 · Monitoring and troubleshooting

[中文](../docs/zh/guide/troubleshooting.md) · [English](../docs/en/guide/troubleshooting.md) · `guide/troubleshooting.md`　｜　**按症状重排**

第一屏回答「现在应该先查什么」。后面再解释指标、事件和历史保存范围。

1. **三项初检**　分别执行 `health_check`、`help`、`daemon status`。标明前两项走 HTTP，最后一项读取本机工作区。
2. **按现象定位**　按连接失败、401/403、404 或 MCP 缺失、503、定时器未执行、任务排队、Skill 过期给出检查命令和恢复信号。
3. **追踪一次调用**　列出 `request_id`、`execution_id`、`worker_id`、`task_id` 和 `request_key`，示范从一条错误响应找到日志与执行记录。
4. **查询资源和调度状态**　区分机器、服务进程和独立任务的指标。用 `schedules[]` 逐项看 `state`、`error`、`skipped` 和 `next_run_at`。
5. **订阅事件**　展示 Python 事件回调、退订和回查记录。说明事件可能漏报，给出结果复查路径。

**读完可验证**　给出一个服务已就绪但定时器未运行的案例，读者能找到对应定时器和错误。字段按[实际返回结构](../flowllm/jobs/executor.py)校正。

**延伸阅读**　[内置 Job 与参数](#doc-20)

<a id="developers"></a>

## 六、开发者 · Developers

给准备写代码的人三条路。独立应用从 13 开始，接到已有项目从 14 开始，多应用复用从 15 开始。开源协作放在同一栏末尾。

### 开发与扩展 · Build and extend

<a id="doc-13"></a>

#### 13　开发第一个应用 · Build your first app

[中文](../docs/zh/developers/first-app.md) · [English](../docs/en/developers/first-app.md) · `developers/first-app.md`　｜　**从快速入门移入**

沿用 FlowDemo，把每一步对应到仓库里的真实文件，最后得到自己的命令。

1. **先看最小项目**　给出包目录、CLI 入口、应用类、配置资源和双语期望结果。
2. **写组件和 Step**　对照 `Greeter`、`GreetRequest`、`GreetStep` 与 `LanguagesStep`，补齐[当前实现](../flowdemo/flowdemo/greetings.py)里的 `output_model`。
3. **定义应用**　配置 `Application.modules`、`__all__` 和 `AppSpec`。区分声明注册名、导出类和加载模块。
4. **组装 Job**　逐段解释 `backend`、`refs`、`enabled`、`expose`、`effect` 和角色可见范围，连接到[示例配置](../flowdemo/flowdemo/default.yaml)。
5. **改成自己的命令**　列出包名、类名、脚本入口和资源路径要同步修改的地方。安装 `myapp`，在两个终端启动、调用并停服。

**读完可验证**　执行 `myapp greet name=Flow language=zh` 得到 `你好，Flow！`，能用 `help` 核对应用暴露的参数。

**延伸阅读**　[自动生成 Skill](#doc-09) 或 [插件开发](#doc-15)

<a id="doc-14"></a>

#### 14　嵌入已有应用 · Embed FlowLLM

[中文](../docs/zh/developers/embedding.md) · [English](../docs/en/developers/embedding.md) · `developers/embedding.md`　｜　**从集成移入**

先让读者选择在宿主中直接运行，还是连接另一进程里的服务。

1. **选择接入方式**　按是否共用进程、由谁管理资源、需要什么凭证对照 SDK、HttpClient 和 MCPClient。
2. **在进程内调用**　`async with FlowDemo()` 处理单次示例，长期宿主显式管理启动和关闭，演示 `call()` 与 `stream()`。
3. **借用宿主资源**　用已启动的组件说明 `borrowed`、日志、`scope` 和按需加载。解释多副本场景由哪个实例启动调度。
4. **连接已运行的服务**　对照 `list_actions()`、`call()` 和关闭连接的步骤，标注返回类型、异常和工具名称。

**读完可验证**　进程内调用无需监听端口。宿主借出的组件在应用退出后仍可用，最后由宿主关闭。

**延伸阅读**　[调用接口](#doc-18)

<a id="doc-15"></a>

#### 15　插件开发 · Develop plugins

[中文](../docs/zh/developers/plugins.md) · [English](../docs/en/developers/plugins.md) · `developers/plugins.md`　｜　**从集成移入**

以最小 ping 插件讲清安装、发现、启用、授权和发布。

1. **建立可安装的插件包**　展示 `pyproject.toml`、`flowllm.plugins` 入口、模块和 `plugin.yaml` 的关系。
2. **增加一个 Step**　用 `PingStep`、清单中的 `backends` 和 `application_defaults` 组装 `ping`，解释入口模块与名称限制。
3. **检查并启用**　依次运行 `plugins list`、`plugins inspect`，在应用配置中选择插件并开放目标 Job。区分已安装与当前应用已加载。
4. **验证和分发**　检查缺少清单、重名、依赖版本与未授权的情况。构建 wheel，确认包含清单，在干净环境安装后再试。

**读完可验证**　启用且授权后 `flowllm ping` 返回 `pong`。仅安装、尚未启用时不能调用。可回查[插件管理器](../flowllm/plugin/manager.py)。

**延伸阅读**　[开发与贡献](#doc-17)

### 开源项目 · Open source

<a id="doc-16"></a>

#### 16　项目 README · Project README

[中文](../README_ZH.md) · [English](../README.md) · `README_ZH.md`　｜　**镜像仓库原文**

保留 GitHub 首页作为项目概览。站点仍从根目录读取两种语言的 README，避免在文档目录复制正文。

1. **FlowLLM 是什么？为什么用 FlowLLM？**　保留 Logo、项目简介、两排徽章和动态图。图前介绍开发 Python 应用、开放接口和生成 Skill。图后用 Finance MCP 的一次快讯查询，解释怎样复现 Agent 调用、同步参数说明、限制下载权限和定时采集数据。
2. **快速开始**　介绍 FlowDemo 的两个 Job。在终端 A 安装并启动服务，在终端 B 发出请求，核对 `answer`。提供安装选项、Web 页面和首页示例入口。
3. **接入 Agent**　导出 `SKILL.md`，加载后让 Agent 先查语言、再发问候。用调用记录核对参数和结果。
4. **切换接口与开发应用**　展开四种调用示例，查看状态并停止服务。阅读 `GreetStep`，修改一行问候模板，再从不同客户端验证。流式输出、调度和独立任务放在展开项里。
5. **文档与项目**　文档入口对齐五个 Tab。说明相关项目各自如何实现，保留贡献指南、私密报告和许可证链接。

**读完可验证**　README 独立阅读时仍能跑通示例。站内点击文档地址留在当前构建中，仓库源码链接能回到正确文件。

**延伸阅读**　[开发与贡献](#doc-17)

<a id="doc-17"></a>

#### 17　开发与贡献 · Contributing

[中文](../CONTRIBUTING_ZH.md) · [English](../CONTRIBUTING.md) · `CONTRIBUTING_ZH.md`　｜　**镜像仓库原文**

让首次贡献者知道要改哪里、怎样验证、提交时附什么。

1. **准备环境和源码地图**　按框架、应用示例、文档站列出安装方式、目录职责和测试入口。
2. **增加一个内置 Job**　从声明 Step、注册和配置到发布范围，列出需要同步核对的 `help`、MCP、Skill 和示例。
3. **检查与测试**　按文档、Python、服务进程、安装包四类改动列相应检查和结果。
4. **更新双语文档**　说明新增页面如何注册 Tab 和分组、维护双语链接与示例标记、构建并预览。
5. **构建与提交**　保留仓库已有的发布说明，列出 PR 中应附的用户可见变化、验证证据和私密问题报告入口。

**读完可验证**　首次贡献者能按[文档工作流](../.github/workflows/_build-docs.yml)复现检查，定位一个丢失的翻译或链接。

**延伸阅读**　[项目 README](#doc-16)

<a id="reference"></a>

## 七、API 参考 · API reference

让读者从接口名、配置键或 Job 名直接找到参数和返回值。保留三篇稳定地址，右侧目录可以直达各接口和具体管理 Job。

### 请求与响应 · Requests and responses

<a id="doc-18"></a>

#### 18　调用接口 · Interfaces

[中文](../docs/zh/reference/interfaces.md) · [English](../docs/en/reference/interfaces.md) · `reference/interfaces.md`　｜　**接口直达**

先给可用性对照表，列出 JSON、流式和管理调用分别支持哪些入口。再按客户端列示例。

1. **CLI**　命令结构、`key=value` 解析、嵌套字段、JSON 引号、`--config`、`--output`、退出码和本地命令范围。
2. **HTTP**　`POST /jobs/{job}`、身份、请求模型、`success`、`answer`、`metadata`。保留「响应字段」和「SSE」小节，解释事件、错误与结束标志。
3. **MCP**　连接路径、发现工具、可选前缀、参数对象和结构化结果。示例从[真实挂载逻辑](../flowllm/services/mcp.py)核对。
4. **Python SDK**　应用上下文、`call`、`stream`、Response 读取方式。远程 Python 客户端链接到嵌入指南。
5. **同端口提供页面**　说明 `/api/{job}` 的 Web 身份、只读限制和响应元数据范围，接到[页面体验](#doc-04)。
6. **常见错误**　按 HTTP 状态、业务错误码、是否适合重试、下一步检查组织表格。从故障排查页链接到错误说明。

**读完可验证**　首页四种调用均能在此找到对应格式。`greet` 的服务请求路径准确写成 `/jobs/greet`，API 示例保留完整可运行代码。

**延伸阅读**　[配置参考](#doc-19) 或 [监控与问题排查](#doc-12)

### 配置与命令 · Settings and commands

<a id="doc-19"></a>

#### 19　配置参考 · Configuration reference

[中文](../docs/zh/reference/configuration.md) · [English](../docs/en/reference/configuration.md) · `reference/configuration.md`　｜　**增加字段查询入口**

用一份可验证的 `app.yaml` 带出配置来源，长表格按配置对象组织。

1. **先检查一份配置**　保留端口 8090、`demo_` 工具前缀和 `viewer` 示例。演示 `config check` 与 `config explain --role viewer --path jobs.version.expose`。
2. **配置从哪里来**　按[加载器](../flowllm/config/loader.py)解释预设、应用、profile、部署文件、CLI 的顺序，标出整体替换的字段和重复键处理。
3. **应用与 Skill**　列出 `AppSpec`、`Profile`、`app`、工作区、实例、静态资源与 `skill` 字段。说明哪些由 Python 声明，哪些由 YAML 选择。
4. **Job 配置**　对照 `components`、`jobs`、`steps`、`refs` 和独立的 `schedules`，给出作用、类型、默认值及约束。
5. **服务、角色与环境变量**　分开列 HTTP、MCP、Web、`access.roles` 和令牌映射。保留 CLI 环境变量优先级、重读时机和常见错误。
6. **守护进程与日志**　列出队列容量、分配资源、状态目录、超时、历史清理与日志轮转。链接[完整默认值](../docs/defaults.yaml)及[字段定义](../flowllm/schema/config.py)。

**读完可验证**　示例中的 `languages` 仍可通过 HTTP 调用，MCP 仅列出 `demo_greet`，读者能定位导致差异的配置项。

**延伸阅读**　[部署与服务管理](#doc-11) 或 [内置 Job 与参数](#doc-20)

<a id="doc-20"></a>

#### 20　内置 Job 与参数 · Built-in jobs and parameters

[中文](../docs/zh/reference/builtin-jobs.md) · [English](../docs/en/reference/builtin-jobs.md) · `reference/builtin-jobs.md`　｜　**增加动作索引**

先按名字找 Job，再看是否需要额外预设和权限。按当前代码清点 10 个内置 Job、32 个管理动作。

1. **内置 Job 一览**　列出 Job、Step、来源、默认发布情况和用途，区分[默认](../flowllm/builtin/config/default.yaml)、[运维](../flowllm/builtin/config/operations.yaml)与[受管](../flowllm/builtin/config/managed.yaml)配置。
2. **基础查询和机器状态**　保留四种方式查版本的例子。分别列出 `version`、`help`、`health_check`、`build_skill`、`machine_status` 的输入与关键结果。
3. **管理动作共同约定**　解释角色、授权目标、`action`、分页、`expected_worker_id` 和 `request_key`，给出查询和状态变更的差别。
4. **manage_jobs**　9 个动作。按查看状态与历史、控制定时器、取消单次执行分组，链接到 Job 与调度。
5. **manage_components**　4 个动作。用 `kind` 和 `name` 说明定位、健康检查、指标查询和不支持的指标。
6. **manage_plugins**　2 个动作。列出已启用插件和查询单个插件详情的返回值，对照本地发现命令。
7. **manage_service**　7 个动作。说明状态、诊断、日志、历史、排空、恢复和重启的参数。用 `restart_id` 跟踪结果。
8. **manage_task**　10 个动作。按类型发现、提交、进度与日志、停止与重试、清理与统计组织。给出与独立任务示例相同的 `task_id` 用法。

**读完可验证**　读者可从 `manage_task action=get` 找到必填的 `task_id` 和返回字段。参数依据[管理](../flowllm/schema/management.py)、[服务](../flowllm/schema/daemon.py)、[任务](../flowllm/schema/task.py)模型核对。

**延伸阅读**　[独立任务](#doc-08) 或 [监控与问题排查](#doc-12)

<a id="reader"></a>

## 八、文档页与导航交互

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

## 九、文件、网址与验收

### 1. 目录直接决定网址

[导航表](navigation.mjs)中的 Tab 标识对应目录名，文章键对应文件名。页面只有一个正式网址，展示名和分组调整不改变网址。站点挂在 `/flowllm/` 下，英文为根路径，中文增加 `zh/`。构建只产出这套结构。之前的编号目录和独立镜像页网址没有跳转或别名。

| 模块 | 源文件 | 英文网址（相对项目根） | 中文网址（相对项目根） |
| --- | --- | --- | --- |
| 首页 | [首页模板](landing.mjs) | `./` | `zh/` |
| 文章 | `docs/{en,zh}/<tab>/<key>.md` | `concepts/jobs/` 等 | `zh/concepts/jobs/` 等 |
| 认识 FlowLLM | `docs/{en,zh}/index.md` | `start/overview/` | `zh/start/overview/` |
| FlowDemo 示例 | `flowdemo/README{,_ZH}.md` | `start/flowdemo/` | `zh/start/flowdemo/` |
| 项目 README | `README{,_ZH}.md` | `developers/readme/` | `zh/developers/readme/` |
| 贡献指南 | `CONTRIBUTING{,_ZH}.md` | `developers/contributing/` | `zh/developers/contributing/` |

在 GitHub 阅读时，文档之间用相对路径，根 README 的官网链接使用完整地址。[构建脚本](build.mjs)根据源文件和发布地址生成相对链接，检查文档归属、中英互链、示例标记和章节锚点。站点、项目包、问题模板与拉取请求模板应一起更新。

### 2. 同一个例子在不同页面讲到哪里

| 主题 | 主文档负责讲完整 | 其他页面保留什么 |
| --- | --- | --- |
| 安装和第一次成功调用 | 02 安装与启动 | 首页保留可复制三步。03 和项目 README 保留独立运行所需的最短命令。其他文章给前置条件和链接 |
| 四种接口 | 18 调用接口 | 首页提供切换，03 用换语言做练习，05 画调用路径，14 解释宿主生命周期。参数表和错误码集中在 18 |
| Skill 与 Agent | 09 讲导出和内容，10 讲接入与核对 | 首页只演示一个请求。配置项回到 19，原始工具名和 MCP 前缀的规则回到 18 |
| Web 页面 | 04 讲操作，19 讲配置 | 11 说明角色和服务部署，18 保留浏览器请求格式。四种接口的示例仍按 CLI、HTTP、MCP、SDK 排列 |
| 调度和独立任务 | 07 讲触发方式，08 讲独立计算 | 12 按症状查错，20 查具体管理动作。首页只放三个场景入口 |

### 3. 哪些内容只维护一份

| 信息 | 维护位置 | 使用方 |
| --- | --- | --- |
| Tab、分组、文章键、顺序、双语短标题 | [导航表](navigation.mjs) | 顶栏、侧栏、首页文档地图、手机菜单、翻页、搜索范围。测试对照两份文档总览 |
| 示例安装、启动、调用 | [快速开始](../docs/zh/start/quickstart.md) 的 `setup`、`start`、`run` 标记 | 首页终端 A 和 CLI 示例 |
| HTTP、MCP、SDK、返回值 | [调用接口](../docs/zh/reference/interfaces.md) 的 `http`、`mcp`、`sdk`、`response` | 接口切换与预期结果 |
| Skill 导出与节选 | [生成指南](../docs/zh/guide/skill.md) 的 `build`、`excerpt` | 首页预览与 Markdown 两个视图 |
| Agent 示例命令 | [接入 Agent](../docs/zh/guide/agents.md) 的 `agent` | 先查语言，再按所在页面的语言发送问候 |
| Step 源码、应用配置 | [README](../README_ZH.md) 的 `tool`，对照[示例源码](../flowdemo/flowdemo/greetings.py)与[配置](../flowdemo/flowdemo/default.yaml) | 架构分镜。请求路径与 Job 名取自同一示例 |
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
| 功能 | 隔离环境安装本地包，运行两终端示例。四种调用均返回 `Hello, Flow!`，生成中英文 Skill。Web 页面与 CLI 都能得到 `你好，Lin！`，最后分别停止两套示例服务 |
