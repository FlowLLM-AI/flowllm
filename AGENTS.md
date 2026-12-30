# FlowLLM development guide

Use [FlowDemo](examples/) to check CLI, HTTP, MCP and Python SDK behavior. Follow a request through [application, job, step and component](docs/en/concepts/architecture.md).

## Language conventions

- Write comments and docstrings in English by default, including comments in configuration files, tests, scripts and documentation examples.
- Use English for all text in images, including SVG titles, descriptions, labels, charts and badges. Apply this rule to generated images in every language edition.

## Ownership and setup

- FlowLLM owns the public API, CLI application, Machine plugin, examples and developer guide. The independent `reme-app` package owns the runtime.
- Run `pip install -e '.[dev]' -e ./examples`. Expose developer contracts from `flowllm`. Only the framework bindings import `reme_app`.
- Subclass `FlowLLMApp` and set `app_name`. Declare application modules with `backends`, packaged defaults with `defaults` (declaring `app_name` starts without inherited defaults) and browser assets with `web_assets`. Register implementations where defined with `@register("name")`. Use `__all__` for public exports.
- Give each [plugin](docs/en/developers/plugins.md) a package under `plugins/<name>/` with one `plugin.yaml`, `components/`, `steps/` and `schema/`. Declare its package in the host entry point group and its defining modules in the manifest. FlowLLM selects Machine. FlowDemo selects Greeting and also provides optional News under both `flowdemo.plugins` and `flowllm.plugins`. Installing a distribution makes it discoverable. Only selected plugins and their dependencies load.

## Runtime boundaries

- Components own shared resources. For replaceable components, define the contract in `components/<kind>/base.py`, register concrete subclasses in their own modules and use `Ref` with the base class. Start dependencies first, close in reverse order and keep resources scoped to the application.
- [Steps](docs/en/concepts/steps.md) read validated `ctx.request`, share intermediate `ctx.values` and add `ctx.metadata`. Declare input through `input_model`. Return the answer from `execute` and use `ctx.emit` for progress.
- Service clients see jobs with `expose: true`. A configured service token grants access to all published jobs. Apply prefixes only to MCP tools. Keep business behavior out of the CLI.
- Schedules invoke jobs. A scheduled step can submit a synchronous [task](docs/en/concepts/tasks.md) to the daemon. Managed tasks survive worker replacement and stop with the daemon. A direct CLI task runs independently.
- Embedding hosts own their application lifecycle. Embedding starts no service, daemon or scheduler by default. Imports must leave logging and the environment unchanged.

## Delivery

- Maintain a single current API across the entire project. Remove superseded imports, configuration keys and examples without adding aliases, migration code or tests for earlier versions.
- Update callers, config, tests, packaging and docs together. Preserve unrelated edits, Git history and source data. Exclude secrets, runtime files, caches and builds.
- Keep dependency versions in `pyproject.toml`. Link to it from guides instead of repeating version numbers.
- Keep this file in English. Pair each README and contributing guide with its `_ZH.md` translation. Mirror paths under `docs/en/` and `docs/zh/`, keep reciprocal links and verify [hand-written Skills](docs/en/guide/skill.md) against `help` and MCP discovery.
- Use isolated workspaces and fake providers. Run focused tests, then `python -m pytest tests -q --cov`, `python -m pyright` and `pre-commit run --all-files`. Build and test the website with `npm run build --prefix website` and `npm test --prefix website`.
- For [local Docker](docs/en/start/quickstart.md#docker) changes, build from the checkout, check authenticated access and confirm that Machine metrics stay private.
- For process changes, verify task identity across a real worker restart. For API or packaging changes, [build and check both distributions](CONTRIBUTING.md#build-and-release), then test all four interfaces from the installed wheels outside the checkout. Only FlowLLM is published. Report untested scenarios.
