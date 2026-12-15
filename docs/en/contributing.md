# Contributing

[中文](../zh/contributing.md)

Reproduce the scenario before changing it. When you change tool arguments, check the request model, `help`, MCP discovery, generated skills, and documented examples together.

## Set up your environment

Use Python 3.11+ on Linux or macOS. From the repository root, run the following commands.

```sh
pip install -e '.[dev]' -e ./docs/flowapp
pip check
flowapp start job=demo name=Flow
```

## Source tree

| Directory | Responsibilities |
| --- | --- |
| [core](../../flowllm/core/) | Application assembly, dependencies, execution context, scheduling, events, and permission scopes |
| [jobs](../../flowllm/jobs/) / [steps](../../flowllm/steps/) | Execution modes, basic queries, and management operations |
| [components](../../flowllm/components/) | Remote clients, the daemon client, and machine metrics |
| [services](../../flowllm/services/) | CLI, HTTP, MCP, and service authentication |
| [config](../../flowllm/config/) / [schema](../../flowllm/schema/) | Argument parsing, configuration loading, and request models |
| [builtin](../../flowllm/builtin/) / [plugin](../../flowllm/plugin/) | Built-in registrations, presets, skill translations, and plugin discovery |
| [daemon](../../flowllm/daemon/) / [task](../../flowllm/task/) | Workspaces, workers, task queues, storage, and subprocesses |
| [Example](../flowapp/) / [Tests](../../tests/) | Installable FlowApp package, unit tests, and cross-process checks |

## Add a built-in tool

1. Consider [registering a step](getting-started/02-first-tool.md) in your application first. Reserve built-ins for functionality shared across applications.
2. Define a step in `steps/system/` or `steps/management/`. Describe parameters with an input model. Group related management operations in one job with an `action` field.
3. Implement [BaseComponent](../../flowllm/core/component.py) for shared resources. Use `bind()` between components and `Ref` in steps.
4. Update the relevant packages’ `__all__` and the [registry](../../flowllm/builtin/__init__.py). Configure the job in a [preset](../../flowllm/builtin/config/). Review default visibility, role restrictions, and output.
5. Test success, denied access, and invalid inputs. Compare actual results with the [built-in jobs reference](reference/03-builtin-jobs.md).

## Checks and tests

```sh
python -m pytest tests/unit/test_build_skill.py tests/integration/test_flowapp.py -q
pre-commit run --all-files
python -m pyright
python -m pytest tests -q --cov
```

Hooks may change imports, formatting, and whitespace. Review the diff before staging. `pre-commit run --all-files` checks files tracked by Git. For a new file, run `pre-commit run --files path/to/file`.

Use isolated workspaces and test credentials. When changing service or task lifecycles, run the [restart test](../../tests/integration/test_restart.py). Verify that the worker changes while the task keeps its PID and continues reporting progress.

## Documentation and examples

Start tutorials with a runnable command or snippet and explain the expected result. Keep parameter definitions in the [reference](reference/01-api.md) and link to them. When changing navigation, check the README, [documentation index](index.md), and relative links on each page.

Run `flowapp build skill` to check `skills/flowapp/SKILL.md`. Run `flowapp build skill language=zh` to check the same file in Chinese. Edit the [shared layout](../../flowllm/builtin/skill/SKILL.md.tmpl) or [application instructions](../flowapp/flowapp/default.yaml) at the source. Keep generated skills out of the framework repository.

### Clone badge

The [clone badge](../figure/clones.svg) shows the total clone count for the 14 days before the last refresh. It stays at that value until the next refresh. Run `python .github/scripts/update_clone_badge.py` with an authenticated GitHub CLI to refresh it. Adding the `FLOWLLM_TRAFFIC_TOKEN` Actions secret with read-only repository administration access enables [daily updates](../../.github/workflows/clone-badge.yml). The workflow commits the SVG to `main` only when it changes.

## Build and release

```sh
python -m build
python -m twine check --strict dist/*
```

Set the three-part framework version (`major.minor.patch`) only in [flowllm/_version.py](../../flowllm/_version.py). Packaging and the runtime share this value. To display it, use `flowllm.__version__` or run `flowllm start job=version`.

The [test workflow](../../.github/workflows/unittest.yml) covers Python 3.11, 3.12, and 3.13. Run the full suite with `--cov` to check the 70% threshold in [pyproject.toml](../../pyproject.toml). Before releasing, install the built wheel in a clean environment, then test the CLI, presets, skill resources, and all four interfaces outside the checkout.

Check the tag against `flowllm.__version__` before publishing. Review the [release workflow](../../.github/workflows/python-publish.yml) at the target commit first. Publishing a GitHub Release can upload the package to PyPI, including for a prerelease.

[Documentation](index.md) · [Project home](../../README.md)
