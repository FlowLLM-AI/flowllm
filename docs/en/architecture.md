# Core concepts and architecture

[中文](../zh/architecture.md)

Each [Application](../../flowllm/core/application.py) owns its configuration, components and jobs. [FlowDemo](../../flowdemo/flowdemo/__init__.py) defines two jobs, `greet` and `languages`. Both use one `Greeter`. The CLI, MCP, HTTP and Python SDK call those jobs without separate implementations.

Run `flowdemo start` in terminal A and call `flowdemo greet name=Flow` in terminal B. Run `flowdemo build_skill` against that service for a [guide to the current caller’s commands](getting-started/03-skill.md).

![Remote CLI, HTTP, and MCP share HttpService. The embedded SDK calls the app directly. Both paths run the greet job and return the greeting from GreetStep.](../figure/architecture.svg)

## How a request runs

| Part | Role in the greeting example |
| --- | --- |
| Service | Accepts `POST /greet` and MCP calls at `/mcp`. Checks identity and tool visibility. |
| Application | Holds the configuration, registry, components, and job manager for this instance. |
| Job | `greet` validates `name` and `language` and runs the configured steps in order. |
| Step | Each call creates a new `GreetStep` with its own context. |
| Component | `Greeter` selects a greeting by language. `LanguagesStep` reads the same catalog. |
| Response | `answer` contains the greeting and `metadata` describes the call. |

Steps share a context for the duration of one call. The [response metadata](reference/01-api.md) includes the execution ID and elapsed time.

## How the application comes together

1. **Registration.** `@register` records backend names on a class. Each instance collects the [built-in modules](../../flowllm/builtin/__init__.py), then the decorated classes exported in `__all__` by each module in `Application.modules`, then its chosen plugins. Duplicate names within a type fail setup with both sources.
2. **Assembly.** FlowLLM merges configuration, freezes the registry, and resolves component dependencies and step references. Cycles and type mismatches fail early.
3. **Startup.** Dependencies start first. Instances with scheduling enabled also start background and cron jobs.
4. **Shutdown.** FlowLLM stops scheduling and event delivery, then closes components in reverse startup order. The host closes borrowed resources.

## Choose how to run

| Goal | Entry point | Lifecycle |
| --- | --- | --- |
| Serve multiple clients | `flowdemo start` | The daemon supervises a worker that serves HTTP and MCP and runs the scheduler. |
| Try a single call in a terminal | `flowdemo start job=greet name=Flow` | Create the application, run once, and exit |
| Call from an existing program | `async with FlowDemo() as app` | The host manages the instance. By default it opens no port and starts no scheduler. |
| Run a computation in a separate process | Register a `BaseTask` and submit it | The daemon manages task processes independently. They can survive a worker restart. |

[Steps and components](guides/01-steps.md) · [Process model](operations/01-deployment.md) · [Documentation](index.md)
