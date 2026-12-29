# Core concepts and architecture

[中文](../../zh/concepts/architecture.md)

After [installing FlowDemo](../start/quickstart.md#install-from-source-and-try-flowdemo), try `flowdemo greet name=Flow`. The [application](../../../examples/flowdemo/core/application.py) points to a [default configuration](../../../examples/flowdemo/builtin/config/default.yaml) that selects `greeting`. Follow `defaults.jobs.greet.steps` in the [manifest](../../../examples/flowdemo/plugins/greeting/plugin.yaml) to `greet_step` in the [greeting module](../../../examples/flowdemo/plugins/greeting/steps/greetings.py).

![Remote CLI, HTTP, and MCP share HttpService. The embedded SDK calls the app directly. Both paths run the greet job and return the greeting from GreetStep.](../../figure/architecture.svg)

## How a request runs

Run `flowdemo start` in terminal A and `flowdemo greet name=Flow --json` in terminal B. Compare `metadata.job` and `answer` with the steps below.

| Part | Role in the greeting example |
| --- | --- |
| Service | Accepts `POST /jobs/greet` and MCP calls at `/mcp`. Checks identity and tool visibility. |
| Application | `FlowDemo` extends `FlowLLMApp`. Each instance has its own configuration, registry, components, and job manager. |
| Job | `greet` validates `name` and `language` and runs the configured steps in order. |
| Step | Each call creates a new `GreetStep` with its own context. |
| Component | `LocalGreeter` selects a greeting by language. `LanguagesStep` reads the same catalog. |
| Response | `answer` contains the greeting and `metadata` describes the call. |

Steps in a job share validated input and intermediate values. [Response metadata](../reference/interfaces.md) includes the execution ID and duration. Use `flowdemo help` to inspect the published jobs.

## Where to put new code

Start with the scope of the change. For example, a new way to collect host metrics needs a [Machine](../developers/plugins.md) backend. It can reuse the job name, input validation and all four interfaces.

| Goal | Where to make the change |
| --- | --- |
| Create an application | Subclass [FlowLLMApp](../../../flowllm/core/application.py). Set `app_name` for the application identity and `defaults` for its packaged configuration. |
| Select plugins | Choose plugins in the [application configuration](../../../flowllm/builtin/config/default.yaml). Declare implementation modules and plugin defaults in the [manifest](../../../flowllm/plugins/machine/plugin.yaml). |
| Define inputs and execution order | The [schema](../../../flowllm/plugins/machine/schema/machine.py) validates the request. The [step](../../../flowllm/plugins/machine/steps/machine_status.py) reads `ctx.request` and calls a component. The job configuration orders the steps. |
| Share state or replace an implementation | [BaseMachine](../../../flowllm/plugins/machine/components/machine/base.py) manages caching and concurrent requests. [LocalMachine](../../../flowllm/plugins/machine/components/machine/local.py) reads local metrics. The step depends on `Ref(BaseMachine)`. |

Import public types from [flowllm](../../../flowllm/__init__.py) and the CLI parser, services and clients from [flowllm.core](../../../flowllm/core/__init__.py). Package initializers only expose names. The `reme-app` runtime handles registration, scheduling and process management.

## How the application comes together

1. **Registration.** When building or restoring a plan, the framework registers its built-in backends and loads the modules in each enabled [plugin](../developers/plugins.md) manifest’s `backends`. The application supplies module objects through `FlowLLMApp.backends`. Each app collects only classes defined and marked with `@register` in the selected modules.
2. **Assembly.** The framework merges configuration, freezes the registry, and resolves component dependencies and step references. Cycles and type mismatches fail early.
3. **Startup.** Dependencies start first. Instances with scheduling enabled also start interval and cron timers.
4. **Shutdown.** The framework stops scheduling and event delivery, then closes components in reverse startup order. Each instance owns its component graph.

## Choose how to run

| Goal | Entry point | Lifecycle |
| --- | --- | --- |
| Serve multiple clients | `flowdemo start` | The daemon supervises a worker that serves HTTP and MCP and runs the scheduler. |
| Try a single call in a terminal | `flowdemo run greet name=Flow` | Create the application, run once, and exit |
| Call from an existing program | `async with FlowDemo() as app` | The host manages the instance. By default it opens no port and starts no scheduler. |
| Compute in a separate process | `flowdemo task help` lists directly callable tasks | Manual tasks follow the CLI. A scheduled task follows its daemon and can survive a worker restart. |

[Process model](../guide/deployment.md)
