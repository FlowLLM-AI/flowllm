# Contributing

[中文](CONTRIBUTING_ZH.md)

[Open an issue](https://github.com/FlowLLM-AI/flowllm/issues/new/choose) in English or Chinese for bugs, proposals and questions. For security issues, follow the [private reporting guide](SECURITY.md).

In a pull request, describe the user-visible change and how you tested it. When changing an application’s inputs, check the request model, `help`, MCP discovery, generated skills and examples together.

## Set up your environment

Python 3.11+ on Linux or macOS. Run from the repository root.

```sh
pip install -e '.[dev]' -e ./flowdemo
pip check
```

## Source tree

| Directory | Responsibilities |
| --- | --- |
| [core](flowllm/core/) | Application assembly, dependencies, execution context, scheduling, events, and permission scopes |
| [jobs](flowllm/jobs/) / [steps](flowllm/steps/) | Execution modes, basic queries, and management operations |
| [components](flowllm/components/) | Remote clients, the daemon client, and machine metrics |
| [services](flowllm/services/) | CLI, HTTP, MCP, and service authentication |
| [config](flowllm/config/) / [schema](flowllm/schema/) | Argument parsing, configuration loading, and request models |
| [builtin](flowllm/builtin/) / [plugin](flowllm/plugin/) | Built-in registrations, presets, skill translations, and plugin discovery |
| [daemon](flowllm/daemon/) / [task](flowllm/task/) | Workspaces, workers, task queues, storage, and subprocesses |
| [Example](flowdemo/) / [Tests](tests/) | Installable FlowDemo package, unit tests, and cross-process checks |

## Add a built-in job

1. Consider [registering a step](docs/en/getting-started/02-first-app.md) in your application first. Reserve built-ins for functionality shared across applications.
2. Define a step in `steps/system/` or `steps/management/`. Describe parameters with an input model. Group related management operations in one job with an `action` field.
3. Implement [BaseComponent](flowllm/core/component.py) for shared resources. Use `bind()` between components and `Ref` in steps.
4. Decorate the class with `@register("name")` and export it through `__all__` in a [built-in module](flowllm/builtin/__init__.py). Configure the job in a [preset](flowllm/builtin/config/). Check default visibility, role restrictions and output.
5. Test success, denied access, and invalid inputs. Compare actual results with the [built-in jobs reference](docs/en/reference/03-builtin-jobs.md).

## Checks and tests

```sh
python -m pytest tests/unit/test_build_skill.py tests/integration/test_flowdemo.py -q
pre-commit run --all-files
python -m pyright
python -m pytest tests -q --cov
```

Review changes made by the hooks. Check untracked files with `pre-commit run --files path/to/file`.

The [test workflow](.github/workflows/ci-python-tests.yml) installs the built wheel on Python 3.11, 3.12 and 3.13. A second Python 3.11 run pins each direct runtime dependency to its minimum in `pyproject.toml`. Use a clean Python 3.11 environment to test FlowDemo with the same minimum versions.

```sh
pip install packaging
constraints=$(mktemp)
python .github/scripts/minimum_dependencies.py > "$constraints"
pip install -c "$constraints" -e '.[dev]' -e ./flowdemo
python -m pytest tests/integration/test_flowdemo.py -q
```

Use isolated workspaces and test credentials. When changing service or task lifecycles, run the [restart test](tests/integration/test_restart.py). Verify that the worker changes while the task keeps its PID and continues reporting progress.

## Documentation and examples

Keep examples runnable and parameter definitions in the [reference](docs/en/reference/01-api.md). Update both READMEs and [guide indexes](docs/en/index.md) when moving pages.

Run `flowdemo start` in terminal A. In terminal B, run `flowdemo health_check` and `flowdemo build_skill language=en --output skills/flowdemo/SKILL.md`. Switch `en` to `zh` for Chinese. Check examples and defaults in a [local build](docs/en/getting-started/03-skill.md). Edit the [shared layout](flowllm/builtin/skill/SKILL.md.tmpl) or [application instructions](flowdemo/flowdemo/default.yaml) at the source. Run `flowdemo daemon stop` from the launch directory when finished. Keep generated skills out of the framework repository.

### Preview GitHub Pages

The [website](website/) builds the README and contribution pages from `README.md` and `CONTRIBUTING.md` in the repository root. The Chinese pages use `README_ZH.md` and `CONTRIBUTING_ZH.md`. Homepage introductions come from the READMEs, FlowDemo pages from `flowdemo/`, and other guides from `docs/en/` and `docs/zh/`.

Link to GitHub Pages for documentation in the root READMEs. The build converts those links to relative paths for local previews. From the repository root, use Node.js 22 and Python to preview the site.

```sh
npm ci --prefix website --ignore-scripts
npm run build --prefix website
npm test --prefix website
python -m http.server 4178 --bind 127.0.0.1 --directory website/dist
```

Open `http://127.0.0.1:4178/`. Rebuild after editing. Keep `website/dist/` out of Git.

[Documentation CI](.github/workflows/ci-docs.yml) checks pull requests. [Deployment](.github/workflows/deploy-docs.yml) publishes [the site](https://flowllm-ai.github.io/flowllm/) from `main`. Both use the [same build and tests](.github/workflows/_build-docs.yml) to verify links, translations and tab navigation. You can run either workflow manually in GitHub Actions.

### Clone badge

The [badge](docs/figure/clones.svg) shows GitHub’s 14-day clone count at the last refresh. With GitHub CLI authenticated, run `python .github/scripts/update_clone_badge.py`. For [daily updates](.github/workflows/clone-badge.yml), set the Actions secret `FLOWLLM_TRAFFIC_TOKEN` with read-only repository administration access. Only changes to the SVG are committed.

## Build and release

Use a clean `dist/` directory. The [archive check](.github/scripts/check_distributions.py) requires one FlowLLM wheel and one source archive with the exact version declared in the source. Pass `--tag TAG` to check a release tag, with or without a leading `v`.

```sh
python -m build
python -m twine check --strict dist/*
python .github/scripts/check_distributions.py
```

Set the three-part framework version (`major.minor.patch`) only in [flowllm/_version.py](flowllm/_version.py). Packaging and the runtime share this value. To display it, use `flowllm.__version__` or run `flowllm start job=version`.

Run the full suite with `--cov` to check the 70% threshold in [pyproject.toml](pyproject.toml). Before releasing, install the built wheel in a clean environment, then test the CLI, presets, skill resources, and all four interfaces outside the checkout.

Check the tag against `flowllm.__version__` and review the [release workflow](.github/workflows/release-python.yml). After checks pass, the workflow attaches the tested wheel and source distribution to the GitHub release. Only a full release also publishes those files to PyPI. A prerelease keeps them on GitHub.

[Documentation](docs/en/index.md) · [Project home](README.md)
