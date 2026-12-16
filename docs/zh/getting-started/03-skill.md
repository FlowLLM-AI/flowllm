# 自动生成 Skill

[English](../../en/getting-started/03-skill.md)

`build_skill` 是普通 Job，返回一份 Markdown 指南。已启动服务时运行 `flowdemo build_skill`，只查看当前身份能用的命令。加上 `--output skills/flowdemo/SKILL.md` 就能在客户端保存文件。

![FlowDemo 根据已发布的 Job 和示例参数，生成一份供 Agent 使用的指南。](../../figure/skill.svg)

## 在本地生成中文版

用 `start job=...` 在本地运行同一个 Job。它无需启动服务，还能读取本地配置的示例和默认值。

<!-- example build -->

```sh
flowdemo start job=build_skill language=zh --output skills/flowdemo/SKILL.md
```

`skills/flowdemo/SKILL.md` 节选

<!-- example excerpt -->

```markdown
### `flowdemo greet name=Flow`

按姓名用中文或英文问候用户。

| 参数 | 类型 | 必填 | 默认值 |
|---|---|---|---|
| `name` | string | 否 | `"flowllm"` |
| `language` | en / zh | 否 | `"en"` |

### `flowdemo languages`

列出 greet 支持的语言代码。
```

`build_skill` 的 `language=zh` 指定指南语言。调用 `greet` 时，`language=zh` 指定问候语的语言。生成的指南先介绍 CLI 命令，再说明如何通过 MCP 调用 `greet` 和 `languages`。HTTP 和 Python 用法见[接口参考](../reference/01-api.md)。

## 选择应用、语言和目录

| 需求 | 命令 | 生成位置 |
| --- | --- | --- |
| 读取运行中服务的指南 | `flowdemo build_skill` | 终端 JSON 的 `answer` |
| 在客户端保存远程指南 | `flowdemo build_skill language=zh --output SKILL.md` | 当前目录的 `SKILL.md` |
| 从本地部署配置生成 | `flowdemo start job=build_skill config=app.yaml --output SKILL.md` | 当前目录的 `SKILL.md` |

`--output` 指定完整文件路径，适用于所有 Job。要保留两种语言，可分别指定 `skills/flowdemo/SKILL.md` 和 `skills-zh/flowdemo/SKILL.md`。

## 内容从哪里来

| 内容 | 来源 |
| --- | --- |
| 命令和 MCP 工具名 | [default.yaml](../../../flowdemo/flowdemo/default.yaml) 里公开的 Job 和 `service.mcp` 配置 |
| 参数与默认值 | [GreetRequest](../../../flowdemo/flowdemo/greetings.py) 或 Job 的 YAML `parameters` |
| Job 说明 | 每个 Job 的 `description` 和可选的 `description_zh` |
| 排版与通用文案 | FlowLLM 内置的[模板](../../../flowllm/builtin/skill/SKILL.md.tmpl)、[英文](../../../flowllm/builtin/skill/en.yaml)和[中文](../../../flowllm/builtin/skill/zh.yaml)文案 |

FlowDemo 在配置中只补充了一组示例参数。

```yaml
skill:
  examples:
    greet: {name: Flow}
```

FlowLLM 只校验示例参数，不执行对应 Job。生成器选取第一个已开放 MCP 的示例，给出等价的 JSON 参数。省略示例参数时，指南仍会列出命令和参数表。

本地 `start job=build_skill` 从 Job 定义生成说明，无需启动业务组件。已发布的业务 Step 依赖 `daemon_client` 时，指南会标明需要受管服务。参见[先生成指南再启动服务的例子](../guides/03-tasks.md)。

要补充业务说明，可在[应用配置](../reference/02-configuration.md)中设置 `skill.description` 或 `skill.templates`。引言中的 `$cli_greet` 会展开为 `flowdemo greet name=Flow`。引言引用了不可用的命令时，生成器会跳过整段引言。应用还可以通过 `AppSpec.skill_locales` 按需加载翻译文件。

## 更新与分发

生成 Skill 和启动服务时使用相同的 MCP 前缀，工具名变为 `flowdemo_greet` 和 `flowdemo_languages`。

```sh
flowdemo start job=build_skill language=zh service.mcp.prefix=flowdemo_ --output skills/flowdemo/SKILL.md
flowdemo start service.mcp.prefix=flowdemo_
```

切回默认前缀前，先运行 `flowdemo daemon stop`。

CLI 会创建缺少的父目录。成功后会替换指定的普通文件，拒绝写入目标符号链接。自定义内容请放在模板里。

## 本地文件和远程权限

本地生成时按服务发布规则（`enabled`、`enable_serve`、`service.jobs`）筛选命令。私有任务、定时任务和后台任务不收录。`manage_service` 和 `manage_task` 依赖守护进程托管的 Worker，在本地嵌入式生成时不会出现。指南会标记需要授权的工具，实际权限取决于客户端凭证。

远程调用或受限作用域只列出调用方可见的命令，省略本地地址、自定义引言、示例和默认值。

SDK 调用 `result = await app.call("build_skill", language="zh")` 后，从 `result.answer` 读取 Markdown。`build_skill` 默认开放 HTTP，可用 `jobs.build_skill.enable_serve=false` 关闭。`--output` 由 CLI 处理，路径不会发送给服务端。

下一步 → [接入 Agent](04-agent.md) · [生成器源码](../../../flowllm/steps/system/build_skill.py) · [文档首页](../index.md)
