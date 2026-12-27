# Write an agent Skill

[中文](../../zh/guide/skill.md)

Use a short hand-written guide for the workflow. The service describes the commands and their current inputs. Check the published jobs before you teach an agent to call them.

![From service help to a hand-written Skill](../../figure/skill.svg)

## Check the service

[Start FlowDemo](../start/quickstart.md#install-from-source-and-try-flowdemo) in terminal A. In terminal B, run `flowdemo help` to list the jobs, then inspect the greeting parameters.

<!-- example inspect -->

```sh
flowdemo help name=greet
```

Confirm `parameters.properties.language.enum` lists `en` and `zh`. If you use MCP, check the connection’s tool list for the actual names.

## Install one file

Save the following as `flowdemo/SKILL.md` in your agent’s skills directory. Reload its skills and configure access to the CLI or MCP separately.

<!-- example excerpt -->

```markdown
---
name: flowdemo
description: Use FlowDemo to greet someone in a supported language.
---

Run `flowdemo languages` to list supported language codes.
For an English greeting, run `flowdemo greet name=Flow language=en`.
Replace Flow with the requested name. Report the returned greeting.
For MCP use `languages` with {} and `greet` with {"name":"Flow","language":"en"}.
```

Keep tokens in the agent’s environment. Published jobs can change when plugins or deployment settings change. Verify both commands after updates. Use `--output` to save a job’s answer if needed.

[Verify agent calls](agents.md) · [Job interfaces](../reference/interfaces.md)
