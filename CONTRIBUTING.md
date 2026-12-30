# Contributing

[中文](CONTRIBUTING_ZH.md)

[Open an issue](https://github.com/FlowLLM-AI/flowllm/issues/new/choose) in English or Chinese for bugs, proposals and questions. For security issues, follow the [private reporting guide](SECURITY.md).

In a pull request, describe the user-visible change and how you tested it. When changing an application’s inputs, check the request model, `help`, MCP discovery, hand-written Skills and examples together.

## Set up your environment

Use Python 3.11+ on Linux or macOS. FlowLLM provides the public API and uses `reme-app` for execution. FlowDemo depends on `flowllm`. Install the CLI and greeting demo together. Add `flowllm[agents]` when using agent SDKs.

The minimum-version job uses the lower bounds in [pyproject.toml](pyproject.toml).

```sh
pip install -e '.[dev]' -e ./examples
pip check
```

When editing FlowLLM alongside another project, run `pip install --config-settings editable_mode=strict -e .` from the FlowLLM root in their shared environment. This lets Pyright in the other project resolve local imports. Repeat the command after adding or removing modules.

Read the [development conventions](AGENTS.md). Check the application API here and test shared runtime changes in `reme-app`.

## Source tree

| Directory | Responsibilities |
| --- | --- |
| [FlowLLM](flowllm/) | Public imports, package metadata and CLI entry points |
| [Shared application framework](https://github.com/agentscope-ai/ReMe/tree/main/app/src) | Registry, requests, configuration, components, jobs, services, plugins and tasks |
| [Application](flowllm/core/application.py) | `FlowLLMApp` declares the name, version, logo and default configuration |
| [Core interfaces](flowllm/core/__init__.py) | CLI parsing, HTTP and MCP clients, HTTP service and daemon clients |
| [Machine plugin](flowllm/plugins/machine/) | Optional host metrics, input validation and probes |
| [Greeting plugin](examples/flowdemo/plugins/greeting/) | Bilingual greetings and language discovery enabled by default in FlowDemo |
| [News plugin](examples/flowdemo/plugins/news/) | Optional plugin bundled with FlowDemo and registered for both applications |
| [Example](examples/) / [Tests](tests/) | Installable FlowDemo package, unit tests, and cross-process checks |

## Add an application job

1. [Register a step](docs/en/developers/first-app.md) in your application or plugin.
2. Keep public imports in `flowllm` and reusable execution logic in `reme-app`. Keep application behavior in its application or plugin. Declare model fields in a `Request` subclass and return the result from `execute(self, ctx)`.
3. Use `Ref` to request components. Validate dependencies and operational settings before startup.
4. Register each implementation with `@register("name")` and add its defining module to `backends`. Mark internal jobs with `expose: false`.
5. Cover success, denied access and invalid inputs. Check the [job documentation](docs/en/reference/builtin-jobs.md) against a live service.

## Checks and tests

Validate the default plan and the app without any plugin.

```sh
flowllm config check
flowllm config check 'plugins=[]'
pre-commit run --all-files
python -m pyright
python -m pytest tests -q --cov
```

Review changes made by the hooks. Check untracked files with `pre-commit run --files path/to/file`.

The [test workflow](.github/workflows/ci-python-tests.yml) installs both built wheels outside the checkout on Python 3.11, 3.12 and 3.13. A second Python 3.11 run pins each direct runtime dependency to its minimum in `pyproject.toml`. Use a clean Python 3.11 environment to test FlowDemo with the same minimum versions.

```sh
pip install packaging
constraints=$(mktemp)
python scripts/minimum_dependencies.py > "$constraints"
pip install -c "$constraints" -e '.[dev]' -e ./examples
python -m pytest tests/integration/test_flowdemo.py -q
```

Use isolated workspaces and test credentials. [FlowLLM integration tests](tests/integration/test_flowllm.py) check CLI, HTTP and MCP access to host metrics. [FlowDemo tests](tests/integration/test_flowdemo.py) cover greetings, credentials and the optional News plugin in both apps. Test daemon, CLI and scheduler lifecycle changes in `reme-app`.

For container changes, follow the [local Docker check](docs/en/start/quickstart.md#docker). Verify that `version` succeeds with the token and `machine_status` remains private.

## Documentation and examples

Keep examples runnable and parameter definitions in the [reference](docs/en/reference/interfaces.md). Update both READMEs and [guide indexes](docs/en/index.md) when moving pages.

Run `flowdemo start` in terminal A. In terminal B verify `flowdemo health_check`, `flowdemo help name=greet` and `flowdemo greet name=Flow`. Keep the [hand-written Skill](docs/en/guide/skill.md) aligned with MCP discovery.

### Preview GitHub Pages

The [website](website/) builds the README and contribution pages from `README.md` and `CONTRIBUTING.md` in the repository root. The Chinese pages use `README_ZH.md` and `CONTRIBUTING_ZH.md`. FlowDemo pages come from `examples/`. The homepage uses code blocks marked with `<!-- example … -->` in the bilingual guides.

Add new guides as matching files under `docs/en/<tab>/<page>.md` and `docs/zh/<tab>/<page>.md` with reciprocal language links. Register the page in one group in the [navigation tree](website/navigation.mjs), then update both indexes and the [site tests](website/tests/site.test.mjs).

Link to GitHub Pages for documentation in the root READMEs. The build converts those links to relative paths for local previews. From the repository root, use Node.js 22 and Python to preview the site.

```sh
npm ci --prefix website --ignore-scripts
npm run build --prefix website
npm test --prefix website
python -m http.server 4178 --bind 127.0.0.1 --directory website/dist
```

Open `http://127.0.0.1:4178/`. Rebuild after editing. Keep `website/dist/` out of Git.

[Documentation CI](.github/workflows/ci-docs.yml) checks pull requests. [Deployment](.github/workflows/deploy-docs.yml) publishes [the site](https://flowllm-ai.github.io/flowllm/) from `main`. Both use the [same build and tests](.github/workflows/_build-docs.yml) to verify links, translations and tab navigation. You can run either workflow manually in GitHub Actions.

## Build and release

Start with empty `dist/` and `examples/dist/` directories. The [archive check](scripts/check_distributions.py) verifies that each package contains only its own code, resources and entry points. FlowDemo in `examples/dist/` is for testing only. Release only the FlowLLM files in `dist/`.

```sh
python -m build
python -m build ./examples
python -m twine check --strict dist/* examples/dist/*
python scripts/check_distributions.py
```

Set the three-part application version (`major.minor.patch`) only in [flowllm/_version.py](flowllm/_version.py). Packaging and the runtime share this value. To display it, use `flowllm.__version__` or run `flowllm run version`.

Run the full suite with `--cov` to check the 70% threshold in [pyproject.toml](pyproject.toml). Before releasing, install the built wheel in a clean environment, then test the CLI, packaged defaults, plugin manifests, and all four interfaces outside the checkout.

Check the tag against `flowllm.__version__` and review the [release workflow](.github/workflows/release-python.yml). After checks pass, the workflow attaches the tested wheel and source distribution to the GitHub release. Only a full release also publishes those files to PyPI. A prerelease keeps them on GitHub.
