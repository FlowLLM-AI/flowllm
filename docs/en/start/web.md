# Try the web page

[中文](../../zh/start/web.md)

FlowDemo includes a greeting form. Change the name in your browser, then send the same request from the CLI. Both clients run the same `greet` job.

## Start the local page

[Install FlowDemo](quickstart.md#install-from-source-and-try-flowdemo). In terminal A, run this command from the repository root. A separate workspace and port let you keep the first demo running.

The web page requires a token even on loopback. Generate a temporary value once with `openssl rand -hex 32`. In each of two fresh Bash or Zsh terminals, run this line, paste the same value and press Enter. Input stays hidden.

```sh
read -rs FLOWDEMO_TOKEN && export FLOWDEMO_TOKEN
```

Start the service in terminal A. If it reports `service.web requires the service token`, check that you exported the variable in the terminal where you start the service.

```sh
flowdemo start workspace.root=.flowdemo-web service.port=8091 service.web.enabled=true
```

Leave the service running. See [deployment](../guide/deployment.md) and [web authentication](../reference/configuration.md) before opening the service to other machines.

## Greet Lin in your browser

Open `http://127.0.0.1:8091/` and sign in as `studio` with the token as your password. Change the name to `Lin`, select **中文** and click **Greet**. The heading changes to **你好，Lin！**

## Check the same job in terminal B

```sh
FLOWDEMO_URL=http://127.0.0.1:8091 flowdemo greet name=Lin language=zh
```

The CLI prints `你好，Lin！`. Both clients run `GreetStep` with the same token permissions.

| Client | Request | Access |
| --- | --- | --- |
| [Web form](../../../examples/flowdemo/static/assets/demo.js) | `POST /jobs/greet` | The browser uses the service token as the password. |
| CLI | `POST /jobs/greet` | The CLI reads the same token from `FLOWDEMO_TOKEN`. |

## Inspect the code and stop the service

The [application](../../../examples/flowdemo/core/application.py) declares its static assets. The [configuration](../../../examples/flowdemo/plugins/greeting/plugin.yaml) lists the jobs available to the page. In terminal B, return to the launch directory and stop this instance.

```sh
flowdemo daemon stop workspace.root=.flowdemo-web
```

Run `unset FLOWDEMO_TOKEN` in both terminals so later calls do not send this token to a different instance.

[Build your first app](../developers/first-app.md) · [Interfaces](../reference/interfaces.md)
