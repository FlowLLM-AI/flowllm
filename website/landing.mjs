import { icon, codeBlock, escape } from './ui.mjs'

const clients = { cli: 'CLI', http: 'HTTP', mcp: 'MCP', sdk: 'Python SDK' }

function choices(name, title, items) {
  return `<div class="choices" role="group" aria-label="${title}">${items.map(([id, label], i) =>
    `<button type="button" data-set="${name}" value="${id}" aria-pressed="${i === 0}">${label}</button>`).join('')}</div>`
}

function panels(name, items) {
  return `<div class="panels" aria-live="polite">${items.map(([id, , body], i) =>
    `<div data-show="${name}" data-value="${id}"${i ? ' hidden' : ''}>${body}</div>`).join('')}</div>`
}

function more(url, text) {
  return `<a class="more" href="${url}">${text}${icon('next')}</a>`
}

function hero(page, t, link) {
  const ports = [
    ...Object.entries(clients).map(([id, name]) => [id, name, '#examples']),
    ['file', 'Agent Skill', '#skill'],
    ['steps', t('Jobs & steps', 'Job 与 Step'), '#request'],
  ]
  return `<section class="hero"><div class="wrap">
    <div class="headline">
      <p class="product">FlowLLM <span>v${page.version}</span></p>
      <h1>${t('One Python app.', '一套 Python 代码')} <span>${t('Four ways to call it.', '四种调用方式')}</span></h1>
      <p class="lead">${t('FlowLLM is the reference app and developer guide for reme.app. Build a plugin, then use the same code from CLI, HTTP, MCP or the Python SDK.', 'FlowLLM 是 reme.app 的参考应用和开发手册。跟着示例开发一个插件，让 CLI、HTTP、MCP 和 Python SDK 共用同一份代码。')}</p>
      <div class="actions"><a class="primary" href="#examples">${t('See example', '查看示例')}${icon('arrow')}</a>
        ${more(link('quickstart'), t('Get started', '快速开始'))}</div>
      <p class="platform">${icon('sdk')} Python ${escape(page.python)} <span>·</span> Linux / macOS</p>
    </div>
    <figure class="visual" aria-label="${t('Explore FlowLLM', '探索 FlowLLM')}">
      ${page.illustration}
      ${ports.map(([id, name, href]) => `<a href="${href}" class="port ${id}"${id in clients ? ` data-client="${id}"` : ''}>${icon(id)}${name}</a>`).join('')}
      <button type="button" class="motion" aria-label="${t('Pause animation', '暂停动画')}">${icon('pause')}${icon('play')}</button>
    </figure>
  </div></section>`
}

function examples(t, link, demo) {
  const { setup, start, run, http, mcp, sdk, answer } = demo
  const snippets = {
    cli: ['sh', run, t('The CLI sends a request to the service in terminal A.', 'CLI 会把请求发给终端 A 中的服务。')],
    http: ['sh', http, 'POST /jobs/greet'],
    mcp: ['python', mcp, 'Streamable HTTP · /mcp'],
    sdk: ['python', sdk, t('The SDK runs FlowDemo in the current Python process.', 'SDK 在当前 Python 进程内运行 FlowDemo。')],
  }
  const items = Object.entries(clients).map(([id, name]) => {
    const [lang, source, hint] = snippets[id]
    const label = id === 'sdk' ? name : t('Terminal B · ', '终端 B · ') + name
    return [id, icon(id) + name, `${codeBlock(source, lang, t, label)}<small>${hint}</small>`]
  })
  return `<section id="examples" class="band"><div class="wrap block">
    <p class="kicker">FlowDemo</p>
    <h2>${t('Say hello with FlowDemo', '让 FlowDemo 说声你好')}</h2>
    <p class="lead">${t('Each operation in an app is a job. Switch clients to see how they call the same greet job.', 'FlowDemo 用一个名为 greet 的 Job 返回问候语。选一种方式试试。')}</p>
    ${choices('client', t('Interface', '调用方式'), items)}
    <div class="workbench">
      <div class="setup">
        ${codeBlock(setup, 'sh', t, t('Terminal A · Install', '终端 A · 安装'))}
        <div class="server">${codeBlock(start, 'sh', t, t('Terminal A · Start the service', '终端 A · 启动服务'))}
          <small>${t('Keep this running. Use the same Python environment in terminal B.', '保持服务运行。终端 B 使用同一个 Python 环境。')}</small></div>
        <div class="embedded" hidden>${t('After installation, run the script in your Python environment. The SDK needs no server, port or token.', '安装后，在当前 Python 环境运行脚本即可。无需启动服务、配置端口或令牌。')}</div>
      </div>
      <div class="console">
        ${panels('client', items)}
        <div class="result"><small>${t('Example result', '示例结果')} · answer</small><code>${escape(answer)}</code></div>
      </div>
    </div>
    <div class="links">${more(link('quickstart'), t('Installation guide', '安装与启动'))}
      ${more(link('interfaces'), t('API reference', '接口参数'))}
      ${more(link('web'), t('Try the web page', '体验 Web 页面'))}</div>
    <details class="stop"><summary>${t('Stop the service', '如何停止示例服务？')}</summary>
      ${codeBlock(demo.cli + ' daemon stop', 'sh', t, t('Run in the launch directory', '在启动目录执行'))}</details>
  </div></section>`
}

function skill(t, link, demo) {
  const [languages, greet] = demo.agent.split('\n')
  const items = [
    ['preview', t('Preview', '预览'), `<div class="excerpt">${demo.preview}</div>`],
    ['source', 'Markdown', codeBlock(demo.excerpt, 'markdown', t, t('Excerpt', '指南节选'))],
    ['calls', t('Tool calls', '调用示例'), `<div class="calls">
      ${codeBlock(languages, 'sh', t, 'MCP · languages {}')}
      <code>["en", "zh"]</code>
      ${codeBlock(greet, 'sh', t, `MCP · greet {"name":"Flow","language":"${t('en', 'zh')}"}`)}
      <code>${t('Hello, Flow!', '你好，Flow！')}</code>
    </div>`],
  ]
  return `<section id="skill" class="wrap block split">
    <div>
      <p class="kicker">Agent Skill</p>
      <h2>${t('Give your agent a guide', '教 Agent 调用应用')}</h2>
      <p class="lead">${t('Inspect the live parameters, then save the sample as SKILL.md in your agent’s flowdemo skill folder. Reload skills before testing.', '先查看服务参数，再将右侧示例保存为 Agent 技能目录下的 flowdemo/SKILL.md。重新加载技能后试试这句提示。')}</p>
      ${codeBlock(demo.inspect, 'sh', t, t('Terminal B · Check inputs', '终端 B · 核对参数'))}
      <blockquote>${t('Use FlowDemo to list the supported languages, then greet Flow in English.', '用 FlowDemo 查一下支持哪些语言，然后用中文问候 Flow。')}</blockquote>
      <div class="links">${more(link('skill'), t('Write a Skill', '编写 Skill'))}
        ${more(link('agents'), t('Connect an agent', '接入 Agent'))}</div>
    </div>
    <div class="paper">
      <div class="filename">${icon('file')}skills/${demo.cli}/SKILL.md</div>
      ${choices('skill', t('Guide view', '查看指南'), items)}
      ${panels('skill', items)}
    </div>
  </section>`
}

function request(t, link, demo) {
  const endpoint = 'POST /jobs/' + demo.job
  const paths = [
    ['cli', endpoint, t('The CLI sends an HTTP request. The service checks whether the caller can run greet.', 'CLI 把命令转成 HTTP 请求。服务检查当前用户是否有权调用 greet。'), 'interfaces'],
    ['http', endpoint, t('The service checks access, then passes the JSON body to the job.', '服务检查调用权限，再把 JSON 请求体交给对应的 Job。'), 'interfaces'],
    ['mcp', '/mcp → greet', t('The agent selects the greet tool. The MCP endpoint forwards its arguments to the same job.', 'Agent 选择 greet 工具。MCP 接口将工具参数传给同一个 Job。'), 'agents'],
    ['sdk', 'app.call("greet", …)', t('The Python SDK calls the application directly in this process. No HTTP request is sent.', 'Python SDK 在当前进程里直接调用应用，无需经过 HTTP 服务。'), 'embedding'],
  ]
  const stages = [
    ['job', 'Job', demo.job, t('The application finds greet in its job configuration, validates name and language, then runs its steps in order.', '应用根据配置找到 greet，校验 name 和 language，然后按顺序执行配置中的 Step。'), 'jobs'],
    ['step', 'Step', demo.step + '.execute()', t('Each request gets a new step. It reads the name and language, then calls the shared greeting component.', '每次调用都会创建一个新 Step，读取本次请求的名字和语言，再调用共享的问候组件。'), 'steps'],
    ['component', 'Component', 'Greeter', t('Greeter holds the greeting templates. The languages job reads the available languages from this same instance.', 'Greeter 保存不同语言的问候模板。另一个 Job 叫作 languages，它从同一个组件读取语言列表。'), 'first-app'],
  ]
  const detail = (line, description, key) =>
    `<h3><code>${escape(line)}</code></h3><p>${description}</p>${more(link(key), t('Read the guide', '查看对应文档'))}`
  const entry = paths.map(([id, ...info]) => [id, clients[id], detail(...info)])
  const items = [
    ['entry', 'CLI', panels('client', entry)],
    ...stages.map(([id, label, ...info]) => [id, label, detail(...info)]),
  ]
  return `<section id="request" class="band"><div class="wrap block">
    <p class="kicker">${t('How it works', '工作原理')}</p>
    <h2>${t('How does a greeting work?', '这句问候是怎么生成的？')}</h2>
    <div class="trace">
      ${choices('stage', t('Request path', '请求路径'), items)}
      ${panels('stage', items)}
    </div>
    <div class="links">
      ${more(link('architecture'), t('Architecture', '核心架构'))}
      ${more(link('first-app'), t('Build your first app', '开发第一个应用'))}
      ${more(link('jobs') + t('#requests-and-streaming', '#请求与流式输出'), t('Stream results', '流式返回'))}
      ${more(link('jobs') + t('#schedule-an-existing-job', '#为已有-job-配置调度'), t('Schedule jobs', '定时运行'))}
      ${more(link('tasks'), t('Independent tasks', '独立任务'))}
    </div>
  </div></section>`
}

function directory({ t, tabs, pages }, link) {
  return `<section class="wrap block" id="docs">
    <p class="kicker">${t('Documentation', '文档目录')}</p>
    <h2>${t('What would you like to do next?', '接下来想做什么？')}</h2>
    <div class="directory">${tabs.map(tab => `<details open>
      <summary>${tab.title}${icon('next')}</summary>
      ${tab.groups.map(group => `<h3>${group.title}</h3>
        ${group.keys.map(key => `<a href="${link(key)}">${escape(pages.get(key).label)}</a>`).join('')}`).join('')}
    </details>`).join('')}</div>
    ${more('#examples', t('Back to the example', '再看示例'))}
  </section>`
}

export function landing(page, site, link) {
  const { t } = site
  return `<main id="main">
    ${hero(page, t, link)}
    ${examples(t, link, page.demo)}
    ${skill(t, link, page.demo)}
    ${request(t, link, page.demo)}
    ${directory(site, link)}
  </main>`
}
