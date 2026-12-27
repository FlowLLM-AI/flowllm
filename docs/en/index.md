# Meet FlowLLM

[中文](../zh/index.md)

FlowLLM is the reference app for `reme.app`, the application framework distributed in `reme-ai`. Its [Machine plugin](developers/plugins.md) collects host metrics on demand. This guide teaches the framework through that plugin and a separate greeting app.

[FlowDemo](../../examples/README.md) is a small app built with the framework. It adds two **jobs** to the framework defaults. `languages` lists the languages you can use and `greet` returns a greeting. Both jobs use the same [Python component](../../examples/flowdemo/core/components/greeter.py).

![One greeting job through CLI, MCP, HTTP and SDK](../figure/flowllm-design-animated.svg)

## Get started

[Install and run](start/quickstart.md) · Start `flowdemo start` in one terminal and run `flowdemo greet name=Flow` in another. Look for `Hello, Flow!`. To switch to the reference app, stop the demo with `flowdemo daemon stop` in its launch directory. Then run `pip install -e .` and `flowllm start` in the repository root.

- [FlowDemo example](../../examples/README.md) · Change the language and compare four ways to call the same job.
- [Try the web page](start/web.md) · Submit a form and check the same result from your terminal.

## How it works

- [Architecture](concepts/architecture.md) · Follow a request from the client to Python.
- [Steps and components](concepts/steps.md) · Share resources while keeping requests separate.
- [Jobs and scheduling](concepts/jobs.md) · Return a single result, stream output or run on a schedule.
- [Independent tasks](concepts/tasks.md) · Track a long computation across worker restarts.

## User guide

- [Write an agent Skill](guide/skill.md) · Show agents how to use current service commands.
- [Connect an agent](guide/agents.md) · Set up CLI or MCP access and verify tool calls.
- [Deployment](guide/deployment.md) · Configure a workspace, authenticate callers and restart a worker.
- [Troubleshooting](guide/troubleshooting.md) · Check readiness and trace a failed call.

## Developers

- [Build your first app](developers/first-app.md) · Start with the greeting example and publish your own jobs.
- [Embed an app](developers/embedding.md) · Reuse resources and logging in the host process.
- [Develop plugins](developers/plugins.md) · Package functionality for other apps to enable.
- [Project README](../../README.md) · Explore the project and related applications.
- [Contributing](../../CONTRIBUTING.md) · Prepare your environment and run checks.

## API reference

- [Interfaces](reference/interfaces.md) · CLI, HTTP, MCP, Python SDK, SSE, response fields and error codes.
- [Configuration](reference/configuration.md) · Plugins, overrides, environment variables and visibility.
- [Built-in jobs](reference/builtin-jobs.md) · Queries, management actions and their parameters.
