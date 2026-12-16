# FlowLLM documentation

[中文](../zh/index.md)

Build a Python application once and call it through CLI, MCP, HTTP, or the Python SDK. Generate `SKILL.md` from your application to give an agent commands and examples.

## Get started with FlowDemo

| Guide | What you’ll do |
| --- | --- |
| [Quickstart](getting-started/01-quickstart.md) | Install and start FlowDemo, check readiness and greet someone from another terminal |
| [Startup and authentication](operations/01-deployment.md) | Change the port and workspace or enable tokens |
| [Four interfaces](reference/01-api.md) | Call `greet` via CLI, MCP, HTTP or the in-process SDK |
| [Build your first app](getting-started/02-first-app.md) | Connect two jobs to a shared component and publish them |
| [Generate an agent skill](getting-started/03-skill.md) | Create an English or Chinese guide for your application |
| [Connect an agent](getting-started/04-agent.md) | Ask an agent to discover the available languages and greet someone |

## Build an application

[Architecture](architecture.md) · Follow a request from the client to a Python step.

| Guide | Use it to |
| --- | --- |
| [Steps and components](guides/01-steps.md) | Validate input, pass intermediate results, and reuse clients |
| [Jobs and scheduling](guides/02-jobs.md) | Handle requests, stream responses, run loops, and schedule work |
| [Independent tasks](guides/03-tasks.md) | Submit long-running work and track it across worker restarts |
| [Embed FlowLLM](guides/04-embedding.md) | Call jobs in the host process and share logging and resources |
| [Develop plugins](guides/05-plugins.md) | Package functionality that multiple apps can enable |

## Look up parameters and operate a service

| Reference | Topics |
| --- | --- |
| [Interfaces](reference/01-api.md) | Four entry points, responses, SSE, and errors |
| [Configuration](reference/02-configuration.md) | Presets, precedence, environment variables, roles, and permissions |
| [Built-in jobs and parameters](reference/03-builtin-jobs.md) | 10 built-in jobs, their steps, and 32 management actions |
| [Deployment and service management](operations/01-deployment.md) | Workspaces, authentication, draining, restarts, and shutdown |
| [Monitoring and troubleshooting](operations/02-observability.md) | Readiness, resources, logs, events, and diagnosis |

[Project home](../../README.md) · [Contributing](../../CONTRIBUTING.md) · [FlowDemo source](../../flowdemo/)
