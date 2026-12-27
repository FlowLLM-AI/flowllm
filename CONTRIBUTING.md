# Contributing

[中文](CONTRIBUTING_ZH.md)

[Open an issue](https://github.com/FlowLLM-AI/flowllm/issues/new/choose) in English or Chinese for bugs, proposals and questions. For security issues, follow the [private reporting guide](SECURITY.md).

In a pull request, describe the user-visible change and how you tested it. When changing an application’s inputs, check the request model, `help`, MCP discovery, hand-written Skills and examples together.

## Set up your environment

Use Python 3.11+ on Linux or macOS. Both applications depend on `reme-ai[core]>=0.5.0,<0.6`. Install the reference app and the greeting demo together.

If your package index lacks a compatible `reme-ai`, install a locally built ReMe 0.5 wheel first. Regular CI offers pip a wheel built from a [pinned ReMe commit](.github/actions/reme/action.yml). Release checks require the package from the index. The minimum-version job constrains `reme-ai==0.5.0`. The wheel requests the `core` extra because pip constraints cannot include extras.

```sh
python -m pip install -e '.[dev]' -e ./examples
python -m pip check
```

Read the [development conventions](AGENTS.md). Framework changes and general regression tests live in the ReMe repository. Use a local `reme-ai` wheel to try an unreleased change.

## Source tree

| Directory | Responsibilities |
| --- | --- |
| [FlowLLM](flowllm/) | Public imports, package metadata and CLI entry points |
| [Shared application framework](https://github.com/agentscope-ai/ReMe/tree/ad7c0ddab389fd13e61849c92f5099cfaf4e6bb3/reme/app) | Registry, requests, configuration, components, jobs, services, plugins and tasks |
| [Machine plugin](flowllm/plugins/machine/) | Optional host metrics, input validation and probes |
| [News plugin](examples/flowdemo/plugins/news/) | Optional plugin bundled with FlowDemo and registered for both applications |
| [Example](examples/) / [Tests](tests/) | Installable FlowDemo package, unit tests, and cross-process checks |

## Add an application job

1. [Register a step](docs/en/developers/first-app.md) in your application or plugin.
2. Develop reusable framework logic in ReMe’s `reme/app/`. Keep application behavior in its application or plugin. Declare model fields in a `Request` subclass and return the result from `execute(self, ctx)`.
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
python -m pip install packaging
constraints=$(mktemp)
python scripts/minimum_dependencies.py > "$constraints"
python -m pip install -c "$constraints" -e '.[dev]' -e ./examples
python -m pytest tests/integration/test_flowdemo.py -q
```

Use isolated workspaces and test credentials. [FlowLLM integration tests](tests/integration/test_flowllm.py) check CLI, HTTP and MCP access to host metrics. [FlowDemo tests](tests/integration/test_flowdemo.py) cover greetings, credentials and the optional News plugin in both apps. Test daemon, CLI and scheduler lifecycle changes in ReMe.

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

[Documentation](docs/en/index.md) · [Project home](README.md)
