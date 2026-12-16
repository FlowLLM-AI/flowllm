# Generate an agent skill

[中文](../../zh/getting-started/03-skill.md)

Follow the [quickstart](01-quickstart.md) to install. Skip this step for an existing server. Otherwise run the following in terminal A.

```sh
# HTTP  http://127.0.0.1:8080
# MCP   http://127.0.0.1:8080/mcp
# Optional on loopback. Uncomment and replace the token to enable authentication.
# export FLOWLLM_TOKEN="<your-private-token>"

# Host and port are optional. For these defaults, run flowdemo start.
flowdemo start service.host=127.0.0.1 service.port=8080
```

The default local service needs no token. For an authenticated server, set `FLOWLLM_TOKEN` in terminal B to the token assigned to the agent. For a custom address, set `FLOWLLM_URL` to the service root, such as `http://127.0.0.1:8090`.

## Generate a skill for the current caller

Run this in terminal B. The client writes the Markdown returned by the service to the `--output` path. Choose `en` or `zh` for `language`.

<!-- example build -->

```sh
flowdemo build_skill language=en --output skills/flowdemo/SKILL.md
```

Excerpt from the generated `SKILL.md`

<!-- example excerpt -->

```markdown
### `flowdemo greet`

Greet a person by name in English or Chinese.

| Parameter | Type | Required | Default |
|---|---|---|---|
| `name` | string | No | — |
| `language` | en / zh | No | — |

### `flowdemo languages`

List the language codes accepted by greet.
```

The remote guide lists only commands and MCP tools visible to this identity. It omits the server address, custom examples and parameter defaults. A dash means the value is omitted. Generating a guide does not grant access or write tokens to the file.

Use `flowdemo build_skill language=zh` for a Chinese guide. The `language` argument to `greet` selects the greeting language independently. The generated guide starts with CLI commands, then maps `greet` and `languages` to MCP tools. For HTTP and Python see the [interface reference](../reference/01-api.md).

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

Generate locally with `flowdemo start job=build_skill language=en --output .flowdemo/skills-local/flowdemo/SKILL.md` to include these sample arguments.

![FlowDemo uses its published jobs and examples to generate one agent guide.](../../figure/skill.svg)

```yaml
skill:
  examples:
    greet: {name: Flow}
```

FlowLLM validates the example without running the job. The first example with a published MCP tool also supplies its JSON arguments. Without example values the guide still lists commands and parameters.

Local `start job=build_skill` reads job definitions without starting business components. A published business step that requires `daemon_client` gets a managed-service note. You can [generate a task guide from the running service](../guides/03-tasks.md).

For custom instructions, set `skill.description` or `skill.templates` in [configuration](../reference/02-configuration.md). A template can reference `$cli_greet`, which expands to `flowdemo greet name=Flow`. The generator skips introductions that reference unavailable commands. Packaged translations via `AppSpec.skill_locales` are optional.

## Update and distribute

To prefix MCP tools, run `flowdemo daemon stop` in the launch directory, then restart the service in terminal A. This example uses the default address and port. If you changed ports earlier, run `unset FLOWLLM_URL` in terminal B.

```sh
flowdemo start service.mcp.prefix=flowdemo_
```

Regenerate the guide in terminal B. MCP tools become `flowdemo_greet` and `flowdemo_languages`. The CLI still uses `flowdemo greet`.

```sh
flowdemo build_skill language=en --output skills/flowdemo/SKILL.md
```

Run `flowdemo daemon stop` before switching back to the default prefix.

The CLI creates missing parent directories and replaces the requested regular file only on success. It rejects symbolic links at the target path. Keep custom instructions in the template.

## Local files and remote permissions

The local build uses the service's publication rules (`enabled`, `enable_serve` and `service.jobs`). Private, cron and background jobs are excluded. Daemon-only jobs (`manage_service` and `manage_task`) require a managed worker and are absent from an embedded build. The guide marks authorization requirements. Actual access depends on the client's credentials.

In the SDK, call `result = await app.call("build_skill", language="zh")` and read the Markdown from `result.answer`. The HTTP job is enabled by default. Disable it with `jobs.build_skill.enable_serve=false`. The CLI handles `--output` locally and never sends the path to the server.

Next → [Connect an agent](04-agent.md) · [Generator source](../../../flowllm/steps/system/build_skill.py) · [Documentation](../index.md)
