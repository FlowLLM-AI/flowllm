# 按来源统计消息数

[English](../../en/start/news.md)

手上有三条消息，两条来自 A，一条来自 B。用 News 插件统计各来源的数量。数据来自本次请求，无需联网抓取。先用 FlowDemo，再切换到 FlowLLM。

## 1. 找到已安装的插件

先按[源码安装](quickstart.md#从源码安装并体验-flowdemo)同时安装两个应用。仅安装发布包不会带上 News。两个终端都在仓库根目录使用同一个 Python 环境。如果上次的示例仍在运行，先执行 `flowdemo daemon stop`。

```sh
flowdemo plugin list name=news
flowllm plugin list name=news
```

两份清单都应该能找到 `flowdemo.plugins.news`。[示例包](../../../examples/pyproject.toml)把同一个模块注册到 `flowdemo.plugins` 和 `flowllm.plugins` 两个入口组。两个应用都能发现 News，默认都不启用。

![同一份 News 模块在两个应用的入口组注册。选中后两边都开放 news_report，FlowDemo 另有问候功能，FlowLLM 的主机指标只供内部使用。](../../figure/news.svg)

## 2. 用 FlowDemo 统计

在终端 A 同时选择 Greeting 和 News。命令行给出的插件列表会替换默认选择。

<!-- example newsStart -->

```sh
flowdemo start 'plugins=["greeting","news"]'
```

在终端 B 确认问候仍然可用，再统计这三条消息。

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

[Step](../../../examples/flowdemo/plugins/news/steps/report.py) 接收字符串列表，[计数组件](../../../examples/flowdemo/plugins/news/components/counter/sources.py)把本次请求中相同的字符串归为一组。再试一次 `flowdemo news_report 'sources=["A"]'`，结果只剩 A，数量为 1。

## 3. 切换应用时保留 Machine

两套应用默认都使用 8080 端口。先在终端 B 运行 `flowdemo daemon stop`，再回到终端 A。命令行指定的插件列表会替换配置里的列表，所以要同时列出两个插件。

```sh
flowllm start 'plugins=["machine","news"]'
```

在终端 B 检查两个应用的区别。`flowllm help` 应列出 `news_report`，且不包含 `greet` 和 `machine_status`。接着重复同一条统计请求，再停止服务。

```sh
flowllm news_report 'sources=["A","B","A"]'
flowllm daemon stop
```

两次计数应该相同。`greet` 属于 FlowDemo，FlowLLM 里没有这个 Job。[Machine](../guide/machine.md) 已启用，指标仍然对外隐藏。找不到 `news_report` 时，[依次检查发现、启用和可见性](../developers/testing.md)。
