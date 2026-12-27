# Contributing

[中文](CONTRIBUTING_ZH.md)

[Open an issue](https://github.com/FlowLLM-AI/flowllm/issues/new/choose) in English or Chinese for bugs, proposals and questions. For security issues, follow the [private reporting guide](SECURITY.md).

In a pull request, describe the user-visible change and how you tested it. When changing an application’s inputs, check the request model, `help`, MCP discovery, hand-written Skills and examples together.

## Set up your environment

Use Python 3.11+ on Linux or macOS. Keep a ReMe checkout containing the shared `app/` at `../ReMe2` or adjust `--source`. The development command links that directory into the local checkout. A released FlowLLM wheel includes its own copy and needs no ReMe installation.

```sh
python scripts/sync_framework.py --source ../ReMe2
python -m pip install -e '.[dev]' -e ./flowdemo
python -m pip check
```

Read the [development conventions](AGENTS.md). The local framework link points into the ReMe checkout. Changes made through that link edit the source there.

## Source tree

| Directory | Responsibilities |
| --- | --- |
| [FlowLLM](flowllm/) | Public imports, package metadata and CLI entry points |
| [Shared application framework](https://github.com/agentscope-ai/ReMe/tree/0cdb0912adcef9519071248aad7da5f4c3bf312f/app) | Registry, requests, configuration, components, jobs, services, plugins and tasks |
| [Synchronization](scripts/sync_framework.py) | Link development source or stage a recorded commit for release |
| [News plugin](examples/news/) | Installable example with its own entry point and manifest |
| [Example](flowdemo/) / [Tests](tests/) | Installable FlowDemo package, unit tests, and cross-process checks |

## Add a built-in job

1. Consider [registering a step](docs/en/developers/first-app.md) in your application first. Reserve built-ins for functionality shared across applications.
2. Develop reusable framework logic in ReMe’s `app/`. Keep application behavior in its application or plugin. Declare model fields in a `Request` subclass and return the result from `execute(self, ctx)`.
3. Use `Ref` to request components. Validate dependencies and operational settings before startup.
4. Register each implementation with `@register("name")` and add its defining module to `backends`. Mark internal jobs with `expose: false`.
5. Test success, denied access, and invalid inputs. Compare actual results with the [built-in jobs reference](docs/en/reference/builtin-jobs.md).

## Checks and tests

When a framework default changes, regenerate the reference with `python -m flowllm.app.config > docs/defaults.yaml` and review the diff.

```sh
python -m pytest tests/integration/test_flowdemo.py -q
python -m flowllm.app.config | diff -u docs/defaults.yaml -
pre-commit run --all-files
python -m pyright
python -m pytest tests -q --cov
```

Review changes made by the hooks. Check untracked files with `pre-commit run --files path/to/file`.

The [test workflow](.github/workflows/ci-python-tests.yml) installs the built wheel on Python 3.11, 3.12 and 3.13. A second Python 3.11 run pins each direct runtime dependency to its minimum in `pyproject.toml`. Use a clean Python 3.11 environment to test FlowDemo with the same minimum versions.

```sh
python -m pip install packaging
constraints=$(mktemp)
python scripts/minimum_dependencies.py > "$constraints"
python -m pip install -c "$constraints" -e '.[dev]' -e ./flowdemo
python -m pytest tests/integration/test_flowdemo.py -q
```

Use isolated workspaces and test credentials. When changing service or task lifecycles, run the [restart test](tests/integration/test_restart.py). Verify that the worker changes while the task keeps its PID and continues reporting progress.

## Documentation and examples

Keep examples runnable and parameter definitions in the [reference](docs/en/reference/interfaces.md). Update both READMEs and [guide indexes](docs/en/index.md) when moving pages.

Run `flowdemo start` in terminal A. In terminal B verify `flowdemo health_check`, `flowdemo help name=greet` and `flowdemo greet name=Flow`. Keep the [hand-written Skill](docs/en/guide/skill.md) aligned with MCP discovery.

### Preview GitHub Pages

The [website](website/) builds the README and contribution pages from `README.md` and `CONTRIBUTING.md` in the repository root. The Chinese pages use `README_ZH.md` and `CONTRIBUTING_ZH.md`. FlowDemo pages come from `flowdemo/`. The homepage uses code blocks marked with `<!-- example … -->` in the bilingual guides.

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

Prepare the release in a clean checkout. Resolve uncommitted changes under ReMe’s `app/` and `LICENSE` before pinning. Select the intended ReMe main revision once, then run `python scripts/sync_framework.py --source ../ReMe2 --pin` and record `framework.lock` with the release. Reproduce the same source with `--locked`. Check the bundled `flowllm/app/SOURCE`, license and YAML resources. Use an empty `dist/` directory and run the [archive check](scripts/check_distributions.py).

```sh
python -m build
python -m twine check --strict dist/*
python scripts/check_distributions.py
```

Set the three-part framework version (`major.minor.patch`) only in [flowllm/_version.py](flowllm/_version.py). Packaging and the runtime share this value. To display it, use `flowllm.__version__` or run `flowllm run version`.

Run the full suite with `--cov` to check the 70% threshold in [pyproject.toml](pyproject.toml). Before releasing, install the built wheel in a clean environment, then test the CLI, packaged defaults, plugin manifests, and all four interfaces outside the checkout.

Check the tag against `flowllm.__version__` and review the [release workflow](.github/workflows/release-python.yml). After checks pass, the workflow attaches the tested wheel and source distribution to the GitHub release. Only a full release also publishes those files to PyPI. A prerelease keeps them on GitHub.

[Documentation](docs/en/index.md) · [Project home](README.md)
