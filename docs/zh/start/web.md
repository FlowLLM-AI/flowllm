# 体验 Web 页面

[English](../../en/start/web.md)

FlowDemo 自带一个问候页面。先在浏览器里换个名字，再从命令行发送相同的请求，看看两边如何共用 `greet`。

## 启动本地页面

[安装 FlowDemo](quickstart.md) 后，在终端 A 的仓库根目录执行以下命令。这次使用独立工作区和端口，可以保留原来的示例服务。

```sh
flowdemo start workspace.root=.flowdemo-web service.port=8091 service.web.enabled=true service.web.auth.type=anonymous
```

保持终端 A 运行。这个示例只在本机开放匿名页面。对其他机器开放服务前，先阅读[部署与服务管理](../guide/deployment.md)和 [Web 鉴权配置](../reference/configuration.md)。

## 在浏览器里问候 Lin

打开 `http://127.0.0.1:8091/`，把名字改成 `Lin`，选择「中文」，点击 **Greet**。页面标题会变成 **你好，Lin！**

## 在终端 B 核对同一个 Job

```sh
FLOWLLM_URL=http://127.0.0.1:8091 flowdemo greet name=Lin language=zh
```

返回的 `answer` 也是 `你好，Lin！`。两种请求都执行 `GreetStep`，各自使用对应的访问权限。

| 入口 | 请求 | 权限 |
| --- | --- | --- |
| [浏览器表单](../../../flowdemo/flowdemo/static/assets/demo.js) | `POST /api/greet` | 页面使用 FlowDemo 配置的只读角色 `viewer` |
| CLI | `POST /jobs/greet` | 服务根据调用者身份决定权限。启用令牌后，客户端需设置 `FLOWLLM_TOKEN` |

## 查看实现并停止服务

[应用定义](../../../flowdemo/flowdemo/__init__.py)声明静态资源目录。[应用配置](../../../flowdemo/flowdemo/default.yaml)指定页面角色可以调用的 Job。在终端 B 回到启动目录，停止这次示例使用的服务。

```sh
flowdemo daemon stop workspace.root=.flowdemo-web
```

[开发第一个应用](../developers/first-app.md) · [调用接口](../reference/interfaces.md)
