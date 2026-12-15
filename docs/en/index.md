# FlowLLM documentation

[中文](../zh/index.md)

Define a tool in Python and let people and agents call it via CLI, MCP, HTTP, or the Python SDK. FlowLLM can also generate `SKILL.md` from your app configuration so agents know which tools are available and what arguments to pass.

## Get started

| Goal | Guide | What you’ll do |
| --- | --- | --- |
| Try FlowLLM | [Quickstart](getting-started/01-quickstart.md) | Check that the service is ready |
| Write a tool | [Build your first tool](getting-started/02-first-tool.md) | Run and customize the `demo` greeting tool |
| Give an agent instructions | [Generate an agent skill](getting-started/03-skill.md) | Create `SKILL.md` in English or Chinese |
| Use a tool from an agent | [Connect an agent](getting-started/04-agent.md) | Get `Hello, Flow!` via CLI or MCP |

## Build an application

Start with [Core concepts and architecture](architecture.md) to trace a request from a client to your Python code.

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

[Project home](../../README.md) · [Contributing](contributing.md) · [FlowApp source](../flowapp/)
