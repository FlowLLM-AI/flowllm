# Core concepts and architecture

[中文](../zh/architecture.md)

[FlowApp](../flowapp/flowapp/__init__.py) exposes a Python greeting as the `demo` tool. An agent sending `{"name":"Flow"}` over MCP and a person running `flowapp demo name=Flow` in a terminal both invoke `DemoStep.execute()`.

![Remote CLI, HTTP, and MCP share HttpService. The embedded SDK calls the app directly. Both paths run the demo job and return the greeting from DemoStep.](../figure/architecture.svg)

## How a request runs

| Part | Role in the greeting example |
| --- | --- |
| Service | Accepts `POST /demo` and MCP calls at `/mcp`. Checks identity and tool visibility. |
| Application | Holds the configuration, registry, components, and job manager for this instance. |
| Job | `demo` validates `name` and runs the configured steps in order. |
| Step | Each call creates a fresh `DemoStep` that reads the name and falls back to `flowllm`. |
| Response | `answer` contains the greeting and `metadata` describes the call. |

Each call has its own context. Steps in that call can share intermediate values. FlowLLM adds an execution ID and elapsed time to the result. See [Interfaces](reference/01-api.md).

`flowapp build skill` reads the same configuration and parameter definitions to generate instructions. The agent chooses a client to make the actual call.

## How the application comes together

1. **Registration.** Each application registers built-in backends, runs `AppSpec.register`, then loads the selected plugins. The configured `backend` selects an implementation.
2. **Assembly.** FlowLLM merges configuration, freezes the registry, and resolves component dependencies and step references. Cycles and type mismatches fail early.
3. **Startup.** Dependencies start first. Instances with scheduling enabled also start background and cron jobs.
4. **Shutdown.** FlowLLM stops scheduling and event delivery, then closes components in reverse startup order. The host closes borrowed resources.

## Choose how to run

| Goal | Entry point | Lifecycle |
| --- | --- | --- |
| Try a single call in a terminal | `flowapp start job=demo name=Flow` | Create the application, run once, and exit |
| Call from an existing program | `async with FlowApp() as app` | The host manages the instance. By default it opens no port and starts no scheduler. |
| Serve multiple clients | `flowapp start` | The daemon supervises a worker that serves HTTP and MCP and runs the scheduler. |
| Run a computation in a separate process | Register a `BaseTask` and submit it | The daemon manages task processes independently. They can survive a worker restart. |

**Job or task?** Use a job for a query, streaming response, or scheduled check. Choose an independent task for long computations that must survive worker restarts. Background and cron jobs run inside the worker.

[Steps and components](guides/01-steps.md) · [Process model](operations/01-deployment.md) · [Documentation](index.md)
