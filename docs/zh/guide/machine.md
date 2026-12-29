# 查询主机指标

[English](../../en/guide/machine.md)

参考应用自带 [Machine 插件](../../../flowllm/plugins/machine/plugin.yaml)，采样对象是运行服务的主机。用 [pip 安装 FlowLLM](../start/quickstart.md) 或从源码安装参考应用即可，无需安装 FlowDemo 或 News。

## 1. 确认谁能调用

在终端 A 运行 `flowllm start`，终端 B 运行 `flowllm help`。默认帮助里没有 `machine_status`。服务启动时已加载插件，但这个 Job 的配置是 `expose: false`。在启动目录执行 `flowllm daemon stop` 停止服务。

## 2. 只查内存和网络

在本机的私有环境里，按[鉴权指南](deployment.md)在两个终端设置相同的 `FLOWLLM_TOKEN`。持有有效令牌的客户端可以访问全部已公开的 Job。在终端 A 为本次运行开放主机指标。

```sh
flowllm start jobs.machine_status.expose=true
```

在终端 B 使用相同的目录和 Python 环境。

```sh
flowllm help name=machine_status
flowllm machine_status 'sections=["memory","network"]' --json
```

查看 `answer.sections`。内存采样成功时，`memory.data.used_bytes` 表示已用字节数，`memory.data.usage_percent` 表示使用百分比。先看每项的 `status`，再读取它的 `data`。

## 3. 读取下一次采样

每类指标独立缓存 5 秒。`answer.sampled_at` 表示组装快照的时间。要确认网络探针是否重新采样，比较两次的 `answer.sections.network.sampled_at` 和 `metadata.worker_id`。磁盘和网络速率需要比较同一组件的两次采样。首次读取、组件重启后第一次读取或计数器变小时，对应速率为 `null`。等缓存过期后再查同一个 Worker。

```sh
sleep 6
flowllm machine_status 'sections=["network"]' --json
flowllm daemon stop
```

| 观察到的结果 | 如何理解 |
| --- | --- |
| `network.data.bytes_recv_per_second` | 两次有效采样间平均每秒接收的字节数 |
| `partial` | 部分数据缺失。检查对应类别和它的 `reason`。 |
| `unavailable` | 当前探针无法提供数据，其他类别仍然可能成功。 |
| `unsupported` | 当前主机没有探针支持的设备。例如，`no_devices` 表示 GPU 采集工具未返回显卡。 |
| 请求参数错误 | 使用非空且[不含重复值的类别列表](../reference/builtin-jobs.md)。省略 `sections` 会查询全部七类指标。 |

[请求模型](../../../flowllm/plugins/machine/schema/machine.py)先校验类别名称，通过后 [Step](../../../flowllm/plugins/machine/steps/machine_status.py) 再调用组件采样。下次直接执行 `flowllm start` 时，指标会恢复原先的可见性。要区分主机和 Worker 的资源占用，可查阅[监控与排障](troubleshooting.md)。
