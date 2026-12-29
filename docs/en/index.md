# Meet FlowLLM

[中文](../zh/index.md)

FlowLLM is a Python application framework. Choose an application to start. The published package installs `flowllm`. The example project installs `flowdemo`. The two commands launch different services on the same default port, 8080.

| Your goal | What to install | First check |
| --- | --- | --- |
| Start a local reference service | `pip install flowllm` | Run `flowllm start` in terminal A and `flowllm health_check --json` in terminal B |
| Learn how a job works | [Source checkout](start/quickstart.md#install-from-source-and-try-flowdemo) | After running `flowdemo start`, `flowdemo greet name=Flow` returns `Hello, Flow!` |
| Share a plugin across both apps | [Source checkout with News](start/news.md) | The same list yields the same counts in both hosts |

[FlowDemo](../../examples/README.md) is a small app built with the framework. It adds two **jobs** to the framework defaults. `languages` lists the languages you can use and `greet` returns a greeting. Both jobs use the same [Python component](../../examples/flowdemo/plugins/greeting/components/greeter/local.py).

![One greeting job through CLI, MCP, HTTP and SDK](../figure/flowllm-design-animated.svg)

## Get started

[Install and run](start/quickstart.md) · Choose the release for FlowLLM or install both projects from source. Stop each service from its launch directory before starting another on port 8080.

- [FlowDemo example](../../examples/README.md) · Change the language and compare four ways to call the same job.
- [Share News across apps](start/news.md) · Count the same labels in both hosts.
- [Try the web page](start/web.md) · Submit a form and check the same result from your terminal.

## How it works

- [Architecture](concepts/architecture.md) · Follow a request from the client to Python.
- [Steps and components](concepts/steps.md) · Share resources while keeping requests separate.
- [Jobs and scheduling](concepts/jobs.md) · Return a single result, stream output or run on a schedule.
- [Independent tasks](concepts/tasks.md) · Track a long computation across worker restarts.

## User guide

- [Read host metrics](guide/machine.md) · Select probes and compare two samples.
- [Connect an agent](guide/agents.md) · Set up CLI or MCP access and verify tool calls.
- [Write an agent Skill](guide/skill.md) · Show agents how to use current service commands.
- [Deployment](guide/deployment.md) · Configure a workspace, authenticate callers and restart a worker.
- [Troubleshooting](guide/troubleshooting.md) · Check readiness and trace a failed call.

## Developers

- [Build your first app](developers/first-app.md) · Start with the greeting example and publish your own jobs.
- [Embed an app](developers/embedding.md) · Reuse resources and logging in the host process.
- [Develop plugins](developers/plugins.md) · Package functionality for other apps to enable.
- [Test a plugin](developers/testing.md) · Verify the package, plan and published jobs.
- [Project README](../../README.md) · Explore the project and related applications.
- [Contributing](../../CONTRIBUTING.md) · Prepare your environment and run checks.

## API reference

- [Interfaces](reference/interfaces.md) · CLI, HTTP, MCP, Python SDK, SSE, response fields and error codes.
- [Configuration](reference/configuration.md) · Plugins, overrides, environment variables and visibility.
- [Built-in jobs](reference/builtin-jobs.md) · Queries, management actions and their parameters.
