# Try the web page

[中文](../../zh/start/web.md)

FlowDemo includes a greeting form. Change the name in your browser, then send the same request from the CLI. Both clients run the same `greet` job.

## Start the local page

[Install FlowDemo](quickstart.md). In terminal A, run this command from the repository root. A separate workspace and port let you keep the first demo running.

```sh
flowdemo start workspace.root=.flowdemo-web service.port=8091 service.web.enabled=true service.web.auth.type=anonymous
```

Leave the service running. Anonymous web access is for this machine only. See [deployment](../guide/deployment.md) and [web authentication](../reference/configuration.md) before opening the service to other machines.

## Greet Lin in your browser

Open `http://127.0.0.1:8091/`, change the name to `Lin`, select **中文** and click **Greet**. The heading changes to **你好，Lin！**

## Check the same job in terminal B

```sh
FLOWLLM_URL=http://127.0.0.1:8091 flowdemo greet name=Lin language=zh
```

The response contains `你好，Lin！` in `answer`. Both clients run `GreetStep` with their own permissions.

| Client | Request | Access |
| --- | --- | --- |
| [Web form](../../../flowdemo/flowdemo/static/assets/demo.js) | `POST /api/greet` | The page uses FlowDemo’s read-only `viewer` role. |
| CLI | `POST /jobs/greet` | The service checks the caller’s identity. Set `FLOWLLM_TOKEN` if service authentication is enabled. |

## Inspect the code and stop the service

The [application](../../../flowdemo/flowdemo/__init__.py) declares its static assets. The [configuration](../../../flowdemo/flowdemo/default.yaml) lists the jobs available to the page. In terminal B, return to the launch directory and stop this instance.

```sh
flowdemo daemon stop workspace.root=.flowdemo-web
```

[Build your first app](../developers/first-app.md) · [Interfaces](../reference/interfaces.md)
