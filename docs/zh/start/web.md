# 体验 Web 页面

[English](../../en/start/web.md)

FlowDemo 自带一个问候页面。先在浏览器里换个名字，再从命令行发送相同的请求，看看两边如何共用 `greet`。

## 启动本地页面

[安装 FlowDemo](quickstart.md#从源码安装并体验-flowdemo) 后，在终端 A 的仓库根目录执行以下命令。这次使用独立工作区和端口，可以保留原来的示例服务。

开启网页后，即使只监听本机也必须提供令牌。先用 `openssl rand -hex 32` 生成一次临时值。在两个新开的 Bash 或 Zsh 终端分别运行下面一行，粘贴同一个值后按回车。输入时屏幕不显示令牌。

```sh
read -rs FLOWDEMO_TOKEN && export FLOWDEMO_TOKEN
```

在终端 A 启动。若看到 `service.web requires the service token`，请检查启动命令所在终端是否已导出变量。

```sh
flowdemo start workspace.root=.flowdemo-web service.port=8091 service.web.enabled=true
```

保持终端 A 运行。对其他机器开放服务前，先阅读[部署与服务管理](../guide/deployment.md)和 [Web 鉴权配置](../reference/configuration.md)。

## 在浏览器里问候 Lin

打开 `http://127.0.0.1:8091/`，用用户名 `studio` 和刚才的令牌登录。把名字改成 `Lin`，选择「中文」，点击 **Greet**。页面标题会变成 **你好，Lin！**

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

[应用定义](../../../examples/flowdemo/core/application.py)声明静态资源目录。[应用配置](../../../examples/flowdemo/plugins/greeting/plugin.yaml)声明对外开放的 Job。在终端 B 回到启动目录，停止这次示例使用的服务。

```sh
flowdemo daemon stop workspace.root=.flowdemo-web
```

最后在两个终端执行 `unset FLOWDEMO_TOKEN`，避免后续调用把临时令牌发给其他实例。

[开发第一个应用](../developers/first-app.md) · [调用接口](../reference/interfaces.md)
