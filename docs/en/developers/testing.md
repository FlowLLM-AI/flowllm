# Verify a plugin

[中文](../../zh/developers/testing.md)

Use the [News walkthrough](../start/news.md) as a control before trying your own plugin. The example project provides News for both applications. Work in a clean environment at the repository root.

## 1. Check the package and the plan

```sh
python -m pip install -e '.[dev]' -e ./examples
python -m pip show flowdemo
flowllm plugin list name=news
flowllm config check 'plugins=["news"]'
```

The listing should show `distribution` as `flowdemo`, `module` as `flowdemo.plugins.news` and `selected` as `false` for the default plan. The last command checks an explicit selection without starting a service. After changing entry points, reinstall the [example project](../../../examples/pyproject.toml). After changing the [manifest](../../../examples/flowdemo/plugins/news/plugin.yaml), restart the service.

## 2. Separate discovery from permission

| Check | Evidence | If it fails |
| --- | --- | --- |
| Discovery | Both apps list News | Confirm the Python environment and entry point group |
| Activation | `config check` accepts the plugin | Check the package data, relative modules and declared dependencies |
| Publication | `flowllm help name=news_report` shows `sources` on the running News service | Check the active service address and the job's `enabled` and `expose` settings |
| Execution | Three inputs produce two counts | Check the [step](../../../examples/flowdemo/plugins/news/steps/report.py) and the component it references |

Use the [internal-only configuration](plugins.md) and check that the default jobs remain present. An authenticated client can still only call exposed jobs.

## 3. Prove it across clients

```sh
python -m pytest tests/integration/test_flowdemo.py -q -k news
python -m pytest tests/unit/test_distributions.py -q
```

The [integration tests](../../../tests/integration/test_flowdemo.py) start temporary services and compare CLI, HTTP and MCP against the embedded behavior. They also load the YAML from both editions of the plugin guide. The [archive tests](../../../tests/unit/test_distributions.py) reject missing entry points and resources. Before releasing, [build and inspect both wheels](../../../CONTRIBUTING.md#build-and-release). Only the reference app is published.
