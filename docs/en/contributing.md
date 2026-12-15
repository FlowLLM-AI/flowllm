# Contributing

[中文](../zh/contributing.md)

When changing an application’s inputs, check the request model, `help`, MCP discovery, generated skills, and examples together.

## Set up your environment

Python 3.11+ on Linux or macOS. Run from the repository root.

```sh
pip install -e '.[dev]' -e ./flowdemo
pip check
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
| [Example](../../flowdemo/) / [Tests](../../tests/) | Installable FlowDemo package, unit tests, and cross-process checks |

## Add a built-in job

1. Consider [registering a step](getting-started/02-first-app.md) in your application first. Reserve built-ins for functionality shared across applications.
2. Define a step in `steps/system/` or `steps/management/`. Describe parameters with an input model. Group related management operations in one job with an `action` field.
3. Implement [BaseComponent](../../flowllm/core/component.py) for shared resources. Use `bind()` between components and `Ref` in steps.
4. Update the relevant packages’ `__all__` and the [registry](../../flowllm/builtin/__init__.py). Configure the job in a [preset](../../flowllm/builtin/config/). Review default visibility, role restrictions, and output.
5. Test success, denied access, and invalid inputs. Compare actual results with the [built-in jobs reference](reference/03-builtin-jobs.md).

## Checks and tests

```sh
python -m pytest tests/unit/test_build_skill.py tests/integration/test_flowdemo.py -q
pre-commit run --all-files
python -m pyright
python -m pytest tests -q --cov
```

Review changes made by the hooks. Check untracked files with `pre-commit run --files path/to/file`.

Use isolated workspaces and test credentials. When changing service or task lifecycles, run the [restart test](../../tests/integration/test_restart.py). Verify that the worker changes while the task keeps its PID and continues reporting progress.

## Documentation and examples

Keep examples runnable and parameter definitions in the [reference](reference/01-api.md). Update both READMEs and [guide indexes](index.md) when moving pages.

Run `flowdemo build skill` to check `skills/flowdemo/SKILL.md`. Run `flowdemo build skill language=zh` to check the same file in Chinese. Edit the [shared layout](../../flowllm/builtin/skill/SKILL.md.tmpl) or [application instructions](../../flowdemo/flowdemo/default.yaml) at the source. Keep generated skills out of the framework repository.

### Preview GitHub Pages

Edit `README.md` and `README_ZH.md` in the repository root. The [website](../../website/) uses them for the README pages and homepage introductions. It reads the FlowDemo pages from `flowdemo/` and the guides from `docs/en/` and `docs/zh/`.

Link to GitHub Pages for documentation in the root READMEs. The build converts those links to relative paths for local previews. From the repository root, use Node.js 22 and Python to preview the site.

```sh
npm ci --prefix website --ignore-scripts
npm run build --prefix website
npm test --prefix website
python -m http.server 4178 --bind 127.0.0.1 --directory website/dist
```

Open `http://127.0.0.1:4178/`. Rebuild after editing. Keep `website/dist/` out of Git.

[Documentation CI](../../.github/workflows/ci-docs.yml) checks pull requests. [Deployment](../../.github/workflows/deploy-docs.yml) publishes [the site](https://flowllm-ai.github.io/flowllm/) from `main`. Both use the [same build and tests](../../.github/workflows/_build-docs.yml) to verify links, translations and tab navigation. You can run either workflow manually in GitHub Actions.

### Clone badge

The [badge](../figure/clones.svg) shows GitHub’s 14-day clone count at the last refresh. With GitHub CLI authenticated, run `python .github/scripts/update_clone_badge.py`. For [daily updates](../../.github/workflows/clone-badge.yml), set the Actions secret `FLOWLLM_TRAFFIC_TOKEN` with read-only repository administration access. Only changes to the SVG are committed.

## Build and release

Use a clean `dist/` directory. The [archive check](../../.github/scripts/check_distributions.py) requires one FlowLLM wheel and one source archive with the exact version declared in the source. Pass `--tag TAG` to check a release tag, with or without a leading `v`.

```sh
python -m build
python -m twine check --strict dist/*
python .github/scripts/check_distributions.py
```

Set the three-part framework version (`major.minor.patch`) only in [flowllm/_version.py](../../flowllm/_version.py). Packaging and the runtime share this value. To display it, use `flowllm.__version__` or run `flowllm start job=version`.

The [test workflow](../../.github/workflows/unittest.yml) covers Python 3.11, 3.12, and 3.13. Run the full suite with `--cov` to check the 70% threshold in [pyproject.toml](../../pyproject.toml). Before releasing, install the built wheel in a clean environment, then test the CLI, presets, skill resources, and all four interfaces outside the checkout.

Check the tag against `flowllm.__version__` and review the [release workflow](../../.github/workflows/python-publish.yml). After checks pass, the workflow attaches the tested wheel and source distribution to the GitHub release. Only a full release also publishes those files to PyPI. A prerelease keeps them on GitHub.

[Documentation](index.md) · [Project home](../../README.md)
