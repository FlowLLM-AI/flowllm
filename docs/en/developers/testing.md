# Verify a plugin

[中文](../../zh/developers/testing.md)

Use the [News walkthrough](../start/news.md) as a control before trying your own plugin. The example project provides News for both applications. Work in a clean environment at the repository root.

## 1. Check the package and the plan

```sh
pip install -e '.[dev]' -e ./examples
pip show flowdemo
flowdemo plugin list name=news
flowllm plugin list name=news
flowllm config check 'plugins=["news"]'
```

Check both listings for `distribution` equal to `flowdemo` and `module` equal to `flowdemo.plugins.news`. Expect `selected` to be `false` in the default plan. The final command checks an explicit selection and exits. Reinstall the [example project](../../../examples/pyproject.toml) after editing entry points. Restart the service after editing its [manifest](../../../examples/flowdemo/plugins/news/plugin.yaml).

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
```

The [integration tests](../../../tests/integration/test_flowdemo.py) start temporary services and compare CLI, HTTP and MCP against the embedded behavior. They also load the YAML from both editions of the plugin guide. Before releasing, [build both distributions](../../../CONTRIBUTING.md#build-and-release) and use the [archive checker](../../../scripts/check_distributions.py) to verify their entry points and packaged resources. Only the reference app is published.
