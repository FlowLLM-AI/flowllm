# Meet FlowLLM

[中文](../zh/index.md)

FlowLLM turns Python code into commands, HTTP endpoints and MCP tools. Python programs can also call the same code in process. We’ll use a greeting to show how it works.

[FlowDemo](../../flowdemo/README.md) is a small app built with the framework. It has two operations, called **jobs**. `languages` lists the languages you can use and `greet` returns a greeting. Both jobs use the same [Python component](../../flowdemo/flowdemo/greetings.py).

![The same greet job is available through CLI, MCP, HTTP and the Python SDK. The app also generates an agent guide.](../figure/flowllm-design-animated.svg)

## Get started

[Install and run](start/quickstart.md) · Start `flowdemo start` in one terminal and run `flowdemo greet name=Flow` in another. Look for `Hello, Flow!`. The separate `flowllm start` command runs the framework’s built-in jobs.

- [FlowDemo example](../../flowdemo/README.md) · Change the language and compare four ways to call the same job.
- [Try the web page](start/web.md) · Submit a form and check the same result from your terminal.

## How it works

- [Architecture](concepts/architecture.md) · Follow a request from the client to Python.
- [Steps and components](concepts/steps.md) · Share resources while keeping requests separate.
- [Jobs and scheduling](concepts/jobs.md) · Return a single result, stream output or run on a schedule.
- [Independent tasks](concepts/tasks.md) · Track a long computation across worker restarts.

## User guide

- [Generate an agent skill](guide/skill.md) · Export a `SKILL.md` for the current caller.
- [Connect an agent](guide/agents.md) · Set up CLI or MCP access and verify tool calls.
- [Deployment](guide/deployment.md) · Configure a workspace, authenticate callers and restart a worker.
- [Troubleshooting](guide/troubleshooting.md) · Check readiness and trace a failed call.

## Developers

- [Build your first app](developers/first-app.md) · Start with the greeting example and publish your own jobs.
- [Embed FlowLLM](developers/embedding.md) · Reuse resources and logging in the host process.
- [Develop plugins](developers/plugins.md) · Package functionality for other apps to enable.
- [Project README](../../README.md) · Explore the project and related applications.
- [Contributing](../../CONTRIBUTING.md) · Prepare your environment and run checks.

## API reference

- [Interfaces](reference/interfaces.md) · CLI, HTTP, MCP, Python SDK, response fields, SSE and error codes.
- [Configuration](reference/configuration.md) · Presets, precedence, environment variables and roles.
- [Built-in jobs](reference/builtin-jobs.md) · Queries, management actions and their parameters.
