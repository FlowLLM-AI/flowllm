# FlowLLM development guide

Use [FlowDemo](flowdemo/) as the reference application for CLI, MCP, HTTP, the Python SDK and generated agent skills. Trace `HTTP / MCP / CLI / SDK → Job → Step → Component`. Verify the [built-in jobs](docs/en/reference/03-builtin-jobs.md) and [architecture](docs/en/architecture.md) against code, config and schemas.

## Responsibilities

- **Registration** uses `@register("name")` on implementation classes. Export them in `__all__` and include their modules in `Application.modules`. YAML selects backend names. Keep module imports in Python.
- **Components** own shared resources. Use `bind()`, start dependencies first and close in reverse, even on failure.
- **[Steps](docs/en/guides/01-steps.md)** validate input and resolve components via `Ref`. Create one instance per call. Keep business logic and resumable downloads in application steps.
- **JobManager** runs requests (`base`), streams (`stream`), loops (`background`) and schedules (`cron`). Separate `init_steps` and `cron_steps`.
- **HttpService** shares authentication, visibility and lifecycle across JSON, SSE and MCP. Remote clients use HTTP. Embedded callers invoke the application directly.

## Runtime boundaries

- Use `steps/system/` for queries and `steps/management/` for administration. Group related actions under one job and step. Explain missing metrics.
- Route `manage_service` and `manage_task` through `DaemonClient`. The [daemon](docs/en/operations/01-deployment.md) owns queues and process control. Independent [Python tasks](docs/en/guides/03-tasks.md) survive worker restarts and cron pauses.
- Keep CLI, HTTP, SDK and permission checks on raw job names. Apply optional prefixes only to MCP tools. Generate [one skill per application](docs/en/getting-started/03-skill.md) with `build_skill`. Use the generic `--output FILE` option for client-side exports. Keep job-specific behavior out of the CLI. Document published CLI commands first and map MCP tools once. Keep generated skills out of this repository.
- Register plugins per application. Intersect permissions by original job name. Reject caller-supplied commands, imports, arbitrary paths, credentials and runtime objects.
- Hosts own logs and borrowed resources. Embedding starts no service, daemon or scheduler by default. Imports must leave logging and environment unchanged and avoid loading servers or probes.

## Delivery

- Declare public exports in `__all__`. Migrate callers, registration, config, tests, packaging and docs together. Remove obsolete APIs.
- Preserve unrelated edits, Git history and source data. Exclude secrets, runtime files, caches and builds.
- Keep `AGENT.md` English-only. Use English for comments, docstrings, defaults and errors. Keep Chinese framework labels in `flowllm/builtin/skill/zh.yaml`. FlowDemo uses job descriptions in `flowdemo/flowdemo/default.yaml` and the shared skill generator. Keep the root `README.md` and `CONTRIBUTING.md` in sync with their `_ZH.md` translations. Mirror the same relative paths under `docs/en/` and `docs/zh/` with reciprocal links and matching examples.
- Use isolated workspaces and fake providers. Run focused tests, then `python -m pytest tests -q --cov`, `python -m pyright` and `pre-commit run --all-files`.
- For process changes, verify task identity across a real restart. For API or packaging changes, test all four interfaces from an installed wheel outside the checkout. Follow the [contributor guide](CONTRIBUTING.md) and report any untested scenarios.
