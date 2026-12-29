# Count items by source

[中文](../../zh/start/news.md)

You have three headlines, two from source A and one from B. Use the News plugin to count them without fetching data. You’ll run it first in FlowDemo and then in FlowLLM.

## 1. Find the installed plugin

Follow the [source installation](quickstart.md#install-from-source-and-try-flowdemo) for both apps. The PyPI package alone does not provide News. Run the commands from the repository root in the same Python environment. Stop the previous demo with `flowdemo daemon stop` if it is running.

```sh
flowdemo plugin list name=news
flowllm plugin list name=news
```

Both listings should identify `flowdemo.plugins.news`. The [example package](../../../examples/pyproject.toml) registers the same module under `flowdemo.plugins` and `flowllm.plugins`. Installing it lets each app find News. Neither app enables it by default.

![Both entry point groups load the same News module. With News selected, both apps expose news_report. FlowDemo adds greetings. FlowLLM keeps machine_status internal.](../../figure/news.svg)

## 2. Run the count in FlowDemo

In terminal A, select Greeting and News. An explicit plugin list replaces the default selection.

<!-- example newsStart -->

```sh
flowdemo start 'plugins=["greeting","news"]'
```

In terminal B, check that greetings still work, then count the three items.

```sh
flowdemo greet name=Flow
flowdemo help name=news_report
```

<!-- example newsCall -->

```sh
flowdemo news_report 'sources=["A","B","A"]'
```

<!-- example newsResult -->

```json
{"A": 2, "B": 1}
```

The [step](../../../examples/flowdemo/plugins/news/steps/report.py) takes a list of strings. Its [counter](../../../examples/flowdemo/plugins/news/components/counter/sources.py) groups equal strings within that request. Try `flowdemo news_report 'sources=["A"]'`. The next result contains only `A` with a count of one.

## 3. Keep Machine when switching apps

Stop the first service with `flowdemo daemon stop` in terminal B. Both apps default to port 8080. In terminal A, list both plugins because a command-line plugin list replaces the configured list.

```sh
flowllm start 'plugins=["machine","news"]'
```

In terminal B, inspect the new service before repeating the request. `flowllm help` should list `news_report` and omit both `greet` and `machine_status`. Repeat the count and stop the service.

```sh
flowllm news_report 'sources=["A","B","A"]'
flowllm daemon stop
```

You should see the same counts. FlowDemo owns `greet`, so you won’t find that job in FlowLLM. [Machine](../guide/machine.md) is active, with its metrics still hidden. For a missing `news_report`, [check discovery, activation and visibility](../developers/testing.md).
