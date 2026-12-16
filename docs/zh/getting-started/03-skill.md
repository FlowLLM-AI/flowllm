# 自动生成 Skill

[English](../../en/getting-started/03-skill.md)

按[快速开始](01-quickstart.md)安装。已有服务可跳过这一步。要启动本机服务，请在终端 A 执行。

```sh
# HTTP  http://127.0.0.1:8080
# MCP   http://127.0.0.1:8080/mcp
# 可选：本机默认免鉴权。启用鉴权时取消下一行注释并替换令牌
# export FLOWLLM_TOKEN="<your-private-token>"

# 地址和端口均可选。使用默认值时可简写为 flowdemo start
flowdemo start service.host=127.0.0.1 service.port=8080
```

本机默认无需 token。开启鉴权后，在终端 B 设置 `FLOWLLM_TOKEN`，使用 Agent 实际获授权的令牌。服务地址有变时设置 `FLOWLLM_URL`，例如 `http://127.0.0.1:8090`。

## 按当前权限生成 Skill

在终端 B 执行。`--output` 把服务返回的 Markdown 保存到客户端，`language` 可选 `zh` 或 `en`。

<!-- example build -->

```sh
flowdemo build_skill language=zh --output skills/flowdemo/SKILL.md
```

生成的 `SKILL.md` 节选

<!-- example excerpt -->

```markdown
### `flowdemo greet`

按姓名用中文或英文问候用户。

| 参数 | 类型 | 必填 | 默认值 |
|---|---|---|---|
| `name` | string | 否 | — |
| `language` | en / zh | 否 | — |

### `flowdemo languages`

列出 greet 支持的语言代码。
```

远程指南只列出当前身份可用的命令和 MCP 工具，不包含服务地址、自定义示例或参数默认值。表格中的 `—` 表示未展示。生成指南不会改变权限，也不会把 token 写入文件。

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

在本地执行 `flowdemo start job=build_skill language=zh --output .flowdemo/skills-local/flowdemo/SKILL.md`，生成的命令会使用以下示例参数。

![FlowDemo 根据已发布的 Job 和示例参数，生成一份供 Agent 使用的指南。](../../figure/skill.svg)

```yaml
skill:
  examples:
    greet: {name: Flow}
```

FlowLLM 只校验示例参数，不执行对应 Job。生成器选取第一个已开放 MCP 的示例，给出等价的 JSON 参数。省略示例参数时，指南仍会列出命令和参数表。

本地 `start job=build_skill` 从 Job 定义生成说明，无需启动业务组件。已发布的业务 Step 依赖 `daemon_client` 时，指南会标明需要受管服务。参见[从运行中的服务生成任务指南](../guides/03-tasks.md)。

要补充业务说明，可在[应用配置](../reference/02-configuration.md)中设置 `skill.description` 或 `skill.templates`。引言中的 `$cli_greet` 会展开为 `flowdemo greet name=Flow`。引言引用了不可用的命令时，生成器会跳过整段引言。应用还可以通过 `AppSpec.skill_locales` 按需加载翻译文件。

## 更新与分发

需要给工具名加前缀时，先在启动目录执行 `flowdemo daemon stop`，然后在终端 A 重启服务。下例使用默认地址和端口。若之前改过端口，在终端 B 执行 `unset FLOWLLM_URL`。

```sh
flowdemo start service.mcp.prefix=flowdemo_
```

在终端 B 重新生成指南。工具名变为 `flowdemo_greet` 和 `flowdemo_languages`。CLI 仍用 `flowdemo greet`。

```sh
flowdemo build_skill language=zh --output skills/flowdemo/SKILL.md
```

切回默认前缀前，先运行 `flowdemo daemon stop`。

CLI 会创建缺少的父目录。成功后会替换指定的普通文件，拒绝写入目标符号链接。自定义内容请放在模板里。

## 本地文件和远程权限

本地生成时按服务发布规则（`enabled`、`enable_serve`、`service.jobs`）筛选命令。私有任务、定时任务和后台任务不收录。`manage_service` 和 `manage_task` 依赖守护进程托管的 Worker，在本地嵌入式生成时不会出现。指南会标记需要授权的工具，实际权限取决于客户端凭证。

SDK 调用 `result = await app.call("build_skill", language="zh")` 后，从 `result.answer` 读取 Markdown。`build_skill` 默认开放 HTTP，可用 `jobs.build_skill.enable_serve=false` 关闭。`--output` 由 CLI 处理，路径不会发送给服务端。

下一步 → [接入 Agent](04-agent.md) · [生成器源码](../../../flowllm/steps/system/build_skill.py) · [文档首页](../index.md)
