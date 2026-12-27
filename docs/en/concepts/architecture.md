# Core concepts and architecture

[中文](../../zh/concepts/architecture.md)

[FlowDemo](../../../flowdemo/flowdemo/__init__.py) uses one `Greeter` component for two jobs. `languages` lists supported languages and `greet` returns a greeting in the chosen language. Both jobs belong to the same [Application](https://github.com/agentscope-ai/ReMe/blob/213853648ef6e9f5220af82ce7574246e8df424b/app/core/application.py).

The CLI and HTTP clients call `/jobs/greet`. MCP clients reach the same service at `/mcp`. The Python SDK can call the application directly in the current process.

![Remote CLI, HTTP, and MCP share HttpService. The embedded SDK calls the app directly. Both paths run the greet job and return the greeting from GreetStep.](../../figure/architecture.svg)

## How a request runs

Run `flowdemo start` in terminal A and call `flowdemo greet name=Flow` in terminal B. Follow that request through the application.

| Part | Role in the greeting example |
| --- | --- |
| Service | Accepts `POST /jobs/greet` and MCP calls at `/mcp`. Checks identity and tool visibility. |
| Application | Holds the configuration, registry, components, and job manager for this instance. |
| Job | `greet` validates `name` and `language` and runs the configured steps in order. |
| Step | Each call creates a new `GreetStep` with its own context. |
| Component | `Greeter` selects a greeting by language. `LanguagesStep` reads the same catalog. |
| Response | `answer` contains the greeting and `metadata` describes the call. |

Steps in a job share validated input and intermediate values. [Response metadata](../reference/interfaces.md) includes the execution ID and duration. Use `flowdemo help` to inspect the published jobs.

## How the application comes together

1. **Registration.** `@register` marks a concrete implementation. The app collects classes declared directly in `backends` modules and enabled [plugins](../developers/plugins.md). Each app owns its registry.
2. **Assembly.** FlowLLM merges configuration, freezes the registry, and resolves component dependencies and step references. Cycles and type mismatches fail early.
3. **Startup.** Dependencies start first. Instances with scheduling enabled also start interval and cron timers.
4. **Shutdown.** FlowLLM stops scheduling and event delivery, then closes components in reverse startup order. The host closes borrowed resources.

## Choose how to run

| Goal | Entry point | Lifecycle |
| --- | --- | --- |
| Serve multiple clients | `flowdemo start` | The daemon supervises a worker that serves HTTP and MCP and runs the scheduler. |
| Try a single call in a terminal | `flowdemo run greet name=Flow` | Create the application, run once, and exit |
| Call from an existing program | `async with FlowDemo() as app` | The host manages the instance. By default it opens no port and starts no scheduler. |
| Compute in a separate process | `flowdemo task help` lists directly callable tasks | Manual tasks follow the CLI. A scheduled task follows its daemon and can survive a worker restart. |

[Steps and components](steps.md) · [Process model](../guide/deployment.md) · [Documentation](../index.md)
