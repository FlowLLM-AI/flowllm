# Read host metrics

[中文](../../zh/guide/machine.md)

The reference app includes [Machine](../../../flowllm/plugins/machine/plugin.yaml). It samples the computer running the service. Use [FlowLLM from PyPI](../start/quickstart.md) or install the bundled application from source. This walkthrough needs neither FlowDemo nor News.

## 1. Check visibility

Run `flowllm start` in terminal A and `flowllm help` in terminal B. The default help omits `machine_status`. The plugin loads at startup, and its job has `expose: false`. Stop that service with `flowllm daemon stop` in the launch directory.

## 2. Request only memory and network data

Use a private local environment. Set the same `FLOWLLM_TOKEN` in both terminals following the [authentication guide](deployment.md). A valid token gives access to all published jobs. In terminal A, enable the metrics job for this run.

```sh
flowllm start jobs.machine_status.expose=true
```

In terminal B, use the same directory and Python environment.

```sh
flowllm help name=machine_status
flowllm machine_status 'sections=["memory","network"]' --json
```

Look under `answer.sections`. For a successful memory probe, `memory.data.used_bytes` is the amount in bytes and `memory.data.usage_percent` is a percentage. Check each section's `status` before reading its `data`.

## 3. Read the next sample

Each section is cached for five seconds. `answer.sampled_at` records when the snapshot was assembled. Compare `answer.sections.network.sampled_at` and `metadata.worker_id` to tell whether a fresh probe ran on the same worker. Disk and network rates need two samples from the same component. A rate is `null` on the first read, after a restart or when the counter decreases. Wait for the cache to expire and retry.

```sh
sleep 6
flowllm machine_status 'sections=["network"]' --json
flowllm daemon stop
```

| Observation | How to read it |
| --- | --- |
| `network.data.bytes_recv_per_second` | Bytes received per second between two usable samples |
| `partial` | Some results are missing. Check the affected section and its `reason`. |
| `unavailable` | The probe could not provide data. Other sections can still succeed. |
| `unsupported` | The host has no supported device for this probe. For example, `no_devices` means the GPU tools returned no cards. |
| Invalid request | Use [distinct section names](../reference/builtin-jobs.md) in a nonempty list. Omit `sections` to sample all seven. |

The [request model](../../../flowllm/plugins/machine/schema/machine.py) checks the section names before the [step](../../../flowllm/plugins/machine/steps/machine_status.py) asks the component to sample them. The next plain `flowllm start` uses the original visibility settings. See [troubleshooting](troubleshooting.md) to distinguish host readings from worker metrics.
