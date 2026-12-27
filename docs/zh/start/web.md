# 体验 Web 页面

[English](../../en/start/web.md)

FlowDemo 自带一个问候页面。先在浏览器里换个名字，再从命令行发送相同的请求，看看两边如何共用 `greet`。

## 启动本地页面

[安装 FlowDemo](quickstart.md#从源码安装并体验-flowdemo) 后，在终端 A 的仓库根目录执行以下命令。这次使用独立工作区和端口，可以保留原来的示例服务。

两个终端都要设置相同的 `FLOWDEMO_TOKEN`。浏览器登录时使用用户名 `studio` 和该令牌。

```sh
flowdemo start workspace.root=.flowdemo-web service.port=8091 service.web.enabled=true
```

保持终端 A 运行。对其他机器开放服务前，先阅读[部署与服务管理](../guide/deployment.md)和 [Web 鉴权配置](../reference/configuration.md)。

## 在浏览器里问候 Lin

打开 `http://127.0.0.1:8091/`，把名字改成 `Lin`，选择「中文」，点击 **Greet**。页面标题会变成 **你好，Lin！**

## 在终端 B 核对同一个 Job

```sh
FLOWDEMO_URL=http://127.0.0.1:8091 flowdemo greet name=Lin language=zh
```

CLI 也会输出 `你好，Lin！`。两种请求都执行 `GreetStep`，同一令牌拥有相同的权限。

| 入口 | 请求 | 权限 |
| --- | --- | --- |
| [浏览器表单](../../../examples/flowdemo/static/assets/demo.js) | `POST /jobs/greet` | 浏览器使用服务令牌登录 |
| CLI | `POST /jobs/greet` | CLI 从 `FLOWDEMO_TOKEN` 读取同一个令牌 |

## 查看实现并停止服务

[应用定义](../../../examples/flowdemo/core/application.py)声明静态资源目录。[应用配置](../../../examples/flowdemo/builtin/config/default.yaml)声明对外开放的 Job。在终端 B 回到启动目录，停止这次示例使用的服务。

```sh
flowdemo daemon stop workspace.root=.flowdemo-web
```

[开发第一个应用](../developers/first-app.md) · [调用接口](../reference/interfaces.md)
