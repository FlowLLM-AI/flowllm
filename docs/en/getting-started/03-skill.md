# Generate an agent skill

[中文](../../zh/getting-started/03-skill.md)

`build_skill` is a regular job that returns a Markdown guide. With the service running, use `flowdemo build_skill` to see commands available to your identity. Add `--output skills/flowdemo/SKILL.md` to save the guide on the client.

![FlowDemo uses its published jobs and examples to generate one agent guide.](../../figure/skill.svg)

## Generate the guide locally

Run the same job with `start job=...` to include local examples and defaults without starting a service.

<!-- example build -->

```sh
flowdemo start job=build_skill --output skills/flowdemo/SKILL.md
```

Excerpt from `skills/flowdemo/SKILL.md`

<!-- example excerpt -->

```markdown
### `flowdemo greet name=Flow`

Greet a person by name in English or Chinese.

| Parameter | Type | Required | Default |
|---|---|---|---|
| `name` | string | No | `"flowllm"` |
| `language` | en / zh | No | `"en"` |

### `flowdemo languages`

List the language codes accepted by greet.
```

Use `flowdemo build_skill language=zh` for a Chinese guide. The `language` argument to `greet` selects the greeting language independently. The generated guide starts with CLI examples, then maps `greet` and `languages` to MCP tools. For HTTP and Python see the [interface reference](../reference/01-api.md).

## Choose an application, language, and directory

| Goal | Command | Output |
| --- | --- | --- |
| Read a running service’s guide | `flowdemo build_skill` | `answer` in the JSON response |
| Save a remote guide on the client | `flowdemo build_skill language=zh --output SKILL.md` | `SKILL.md` in the current directory |
| Use a local deployment configuration | `flowdemo start job=build_skill config=app.yaml --output SKILL.md` | `SKILL.md` in the current directory |

`--output` takes a full file path and works with any job. To keep both languages, use `skills/flowdemo/SKILL.md` and `skills-zh/flowdemo/SKILL.md`.

## Where the content comes from

| Content | Source |
| --- | --- |
| Commands and MCP names | Published jobs and `service.mcp` in [default.yaml](../../../flowdemo/flowdemo/default.yaml) |
| Arguments and defaults | [GreetRequest](../../../flowdemo/flowdemo/greetings.py) or a job’s YAML `parameters` |
| Job descriptions | `description` and optional `description_zh` on each job |
| Layout and labels | FlowLLM’s [template](../../../flowllm/builtin/skill/SKILL.md.tmpl) and [English](../../../flowllm/builtin/skill/en.yaml) or [Chinese](../../../flowllm/builtin/skill/zh.yaml) text |

FlowDemo supplies just one example in its configuration.

```yaml
skill:
  examples:
    greet: {name: Flow}
```

FlowLLM validates the example without running the job. The first example with a published MCP tool also supplies its JSON arguments. Without example values the guide still lists commands and parameters.

Local `start job=build_skill` reads job definitions without starting business components. A published business step that requires `daemon_client` gets a managed-service note. You can [generate its guide before starting the service](../guides/03-tasks.md).

For custom instructions, set `skill.description` or `skill.templates` in [configuration](../reference/02-configuration.md). A template can reference `$cli_greet`, which expands to `flowdemo greet name=Flow`. The generator skips introductions that reference unavailable commands. Packaged translations via `AppSpec.skill_locales` are optional.

## Update and distribute

Use the same MCP prefix when generating the skill and starting the service. The tools become `flowdemo_greet` and `flowdemo_languages`.

```sh
flowdemo start job=build_skill service.mcp.prefix=flowdemo_ --output skills/flowdemo/SKILL.md
flowdemo start service.mcp.prefix=flowdemo_
```

Run `flowdemo daemon stop` before switching back to the default prefix.

The CLI creates missing parent directories and replaces the requested regular file only on success. It rejects symbolic links at the target path. Keep custom instructions in the template.

## Local files and remote permissions

The local build uses the service's publication rules (`enabled`, `enable_serve` and `service.jobs`). Private, cron and background jobs are excluded. Daemon-only jobs (`manage_service` and `manage_task`) require a managed worker and are absent from an embedded build. The guide marks authorization requirements. Actual access depends on the client's credentials.

Remote or scoped builds omit local addresses, custom introductions, examples and default values. They only list commands visible to the caller.

In the SDK, call `result = await app.call("build_skill", language="zh")` and read the Markdown from `result.answer`. The HTTP job is enabled by default. Disable it with `jobs.build_skill.enable_serve=false`. The CLI handles `--output` locally and never sends the path to the server.

Next → [Connect an agent](04-agent.md) · [Generator source](../../../flowllm/steps/system/build_skill.py) · [Documentation](../index.md)
