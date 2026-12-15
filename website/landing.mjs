import MarkdownIt from 'markdown-it'
import { icon, codeBlock, repo, escape } from './ui.mjs'

const routes = { cli: 'CLI', mcp: 'MCP', http: 'HTTP', sdk: 'Python SDK' }

// Use the same runnable examples and localized skill excerpts as the guides.
function greeting(peers, readme) {
  const quick = peers.find(p => p.key === 'getting-started/01-quickstart.md')
  const setup = quick.snippets.find(code => code.startsWith('git clone '))
  const run = quick.snippets.find(code => code.includes(' start job='))
  const command = run?.match(/^([\w-]+) start job=([\w-]+) name=Flow$/)
  const tool = readme.snippets.find(code => code.includes('(BaseStep):'))
  const step = tool?.match(/class (\w+)\(BaseStep\)/)?.[1]
  const guide = peers.find(p => p.key.startsWith('getting-started/02-'))
  if (!setup || !command || !step || !guide) throw Error('Check the greeting examples in ' + quick.file)
  const [, cli, job] = command
  const api = peers.find(p => p.key === 'reference/01-api.md')
  const sdk = api.snippets.find(code => code.includes(`await app.call("${job}"`))
  const response = api.snippets.find(code => code.startsWith('{') && code.includes(`"job": "${job}"`))
  if (!sdk || !response) throw Error('Check the SDK and response examples in ' + api.file)
  const { answer } = JSON.parse(response)
  const skill = peers.find(p => p.key === 'getting-started/03-skill.md')
  const build = skill.snippets.find(code => code.startsWith(cli + ' build skill'))
  const excerpt = skill.snippets.find(code => code.startsWith('### `' + cli + ' '))
  if (!build || !excerpt) throw Error('Check the generated guide in ' + skill.file)
  const preview = new MarkdownIt().render(excerpt)
  return { cli, job, step, tool, sdk, guide, setup, run, answer, build, preview }
}

export function landing(page, peers, link) {
  const { t, root, version } = page
  const readme = peers.find(p => p.key === 'readme')
  const [intro, detail] = readme.intro.map(escape)
  const demo = greeting(peers, readme)
  const { cli, guide, setup, run, build, preview } = demo
  const quick = link('getting-started/01-quickstart.md')
  const more = (key, label) => `<a class="more" href="${link(key)}">${label} ${icon('arrow')}</a>`
  const cta = `<a class="btn primary" href="${quick}">${t('Get started', '快速开始')}${icon('arrow')}</a>`
  const controls = Object.entries(routes).map(([id, name]) =>
    `<a class="port ${id}" href="#examples" data-demo="${id}">${icon(id)}${name}</a>`).join('')

  return `<main id="main">
    <section class="hero">
      <div class="hero-inner wrap">
        <div class="headline">
          <a class="version" href="${quick}"><i></i>v${version}<span></span>Python ${escape(page.python)} ${icon('next')}</a>
          <h1>Flow<span>LLM</span></h1>
          <p class="tagline">${intro.replace('级 Python', '级<br>Python')}</p><p class="detail">${detail}</p>
          <div class="actions">${cta}<a class="btn secondary" href="${repo}">${icon('github')}${t('View on GitHub', '查看 GitHub')}</a></div>
        </div>
        <div class="visual">
          ${page.illustration}
          ${controls}
        </div>
      </div>
      <a href="#examples" class="scroll" aria-label="${t('Scroll to examples', '下滑查看示例')}"><span></span></a>
    </section>
    <section id="examples" class="examples block wrap">
      <div class="reveal">
        <div class="eyebrow">${t('Interfaces', '调用方式')}</div>
        <h2>${t('One app.', '一个应用，')} <em>${t('Four interfaces.', '四种调用方式。')}</em></h2>
        <p>${t('FlowDemo lists languages and greets people. Try the same greeting through each interface.', 'FlowDemo 可以查询支持的语言，也能用指定语言问候用户。切换入口，看看同一次问候怎么调用。')}</p>
      </div>
      ${examples(t, demo)}
      <div class="example-links">
        ${more('flowdemo', t('Explore FlowDemo', '查看 FlowDemo 示例'))}
        ${more(guide.key, escape(guide.title))}
        ${more('reference/01-api.md', t('Explore the API', '查看接口文档'))}
      </div>
    </section>
    <section class="skill band"><div class="split wrap block">
      <div class="reveal">
        <div class="eyebrow">Agent Skills</div>
        <h2>${t('Generate', '一条命令生成')}<br><em>${t('SKILL.md', 'SKILL.md')}</em></h2>
        <p>${t('Generate one guide for your app with CLI examples, arguments and the MCP tools you publish. Choose English or Chinese.', 'FlowLLM 根据应用配置生成一份中文或英文指南，列出 CLI 命令、示例参数和已发布的 MCP 工具。')}</p>
        ${codeBlock(build, 'sh', t, '')}
        ${more('getting-started/03-skill.md', t('Generate an agent skill', '查看 Skill 生成指南'))}
      </div>
      <div class="sheets reveal">
        <div class="paper">
          <div class="paper-title">${icon('file')} skills/${cli}/SKILL.md</div>
          ${preview}
        </div>
      </div>
    </div></section>
    ${trace(t, more, demo)}
    <section class="runtime band"><div class="wrap block">
      <div class="reveal"><div class="eyebrow">${t('Execution', '执行方式')}</div>
      <h2>${t('From a single reply', '从即时响应')}<br><em>${t('to a daily routine.', '到每天定时执行。')}</em></h2></div>
      <div class="modes">
        ${[
          ['stream', t('Stream results', '流式返回'), t('Send each chunk as it arrives. Clients can display the first words while the next ones are still being generated.', '每生成一段就发给调用方，客户端可以边接收边展示。'), '02-jobs'],
          ['cron', t('Schedule jobs', '定时运行'), t('Poll for changes at regular intervals, or use cron to run a report every morning.', '按固定间隔轮询变化，或用 cron 每天早上生成一份报告。'), '02-jobs'],
          ['task', t('Keep tasks running', '独立任务'), t('Run long computations in separate processes. Track progress by task ID across worker restarts.', '在独立进程中执行耗时计算。即使 Worker 重启，仍可用任务 ID 跟踪进度。'), '03-tasks'],
        ].map(([mode, name, text, guide]) => `<a class="mode reveal" href="${link('guides/' + guide + '.md')}">
          <div class="signal ${mode}" aria-hidden="true">${signal(mode)}</div>
          <h3>${name}${icon('arrow')}</h3><p>${text}</p></a>`).join('')}
      </div>
    </div></section>
    <section class="finale block">
      <div class="reveal wrap">
        <img src="${root}assets/mark.svg" width="86" height="82" alt="">
        <h2>${t('Build your first app.', '开始开发第一个应用。')}</h2>
        <p>${t('Run FlowDemo on Linux or macOS with', '在 Linux 或 macOS 上运行 FlowDemo，使用')} Python ${escape(page.python)}${t('.', '。')}</p>
        ${codeBlock(setup, 'sh', t, t('Install', '安装'))}
        ${codeBlock(run, 'sh', t, t('Run', '运行'))}
        <div class="answer">${icon('check')}${escape(demo.answer)}</div>
        <div class="actions">${cta}${more('readme', t('Read the README', '阅读 README'))}</div>
      </div>
    </section></main>`
}

function examples(t, { cli, job, tool, sdk, answer }) {
  const start = t('Start the service with ', '先启动服务 ') + `<code>${cli} start</code>`
  const samples = {
    cli: ['sh', `${cli} ${job} name=Flow`, start],
    mcp: ['json', `{\n  "name": "${job}",\n  "arguments": { "name": "Flow" }\n}`, t('Call tools/call at ', '调用 tools/call，连接 ') + '<code>http://127.0.0.1:8080/mcp</code>'],
    http: ['sh', `curl --json '{"name":"Flow"}' \\\n  http://127.0.0.1:8080/${job}`, start],
    sdk: ['python', sdk, t('Run in your Python process.', '直接在 Python 进程中运行。')],
  }
  return `<div class="demo reveal">
    <div class="switcher" role="group" aria-label="${t('Interface', '调用方式')}">
      ${Object.entries(routes).map(([id, name]) => `<button type="button" data-demo="${id}" aria-pressed="${id === 'cli'}">${icon(id)}${name}</button>`).join('')}
    </div>
    <div class="editor"><div>${codeBlock(tool, 'python', t, cli + '/greetings.py')}</div>
      <div aria-live="polite">${Object.entries(samples).map(([id, [lang, code, hint]]) => `
        <div data-panel="${id}" ${id === 'cli' ? '' : 'hidden'}>
        ${codeBlock(code, lang, t, routes[id])}<small>${hint}</small>
        <div class="answer">${icon('check')} ${escape(answer)}</div></div>`).join('')}</div>
    </div>
  </div>`
}

function trace(t, more, { job, step, answer }) {
  const steps = [
    ['Service', 'POST /' + job, t('The HTTP service checks who can call this tool. CLI and MCP use the same service. The embedded SDK starts at the application.', 'HTTP 服务检查调用者身份和权限。CLI 和 MCP 共用这层服务，内嵌 SDK 直接调用应用。')],
    ['Job', job, t('The application finds the job, validates the name and language and runs the configured steps in order.', '应用找到任务，校验 name 和 language，再按配置依次执行各个步骤。')],
    ['Step', step + '.execute()', t('Each call gets its own context. The step asks the shared Greeter component for a greeting.', '每次调用都有独立的上下文。Step 调用共享的 Greeter 组件生成问候语。')],
    ['Response', escape(answer), t('The caller receives the greeting in answer, along with the execution ID and duration in metadata.', '调用方收到 answer 中的问候语，还能在 metadata 中查看执行 ID 和耗时。')],
  ]
  return `<section class="trace wrap split block">
    <div class="sticky"><div class="eyebrow">${t('Architecture', '框架架构')}</div>
      <h2>${t('Inside', '一次请求')}<br><em>${t('a request.', '如何执行？')}</em></h2>
      <p>${t('Follow a greeting from an HTTP request to the answer.', '跟随一次 HTTP 调用，看看问候语是怎样生成的。')}</p>
      ${more('architecture.md', t('Explore the architecture', '了解架构'))}
    </div>
    <ol>${steps.map(([title, line, text], i) => `<li class="reveal"><span>0${i + 1}</span>
      <h3>${title}</h3><code>${line}</code><p>${text}</p></li>`).join('')}</ol>
  </section>`
}

function signal(mode) {
  if (mode === 'cron') return '<div class="dial"><span>09:00</span></div>'
  if (mode === 'task') return '<div class="rings"><span>PID</span></div>'
  return Array.from({ length: 39 }, (_, i) =>
    `<i style="height:${8 + 85 * Math.sin(i * .37) ** 2 * Math.sin(i / 12) ** 2}px;animation-delay:-${i / 11}s"></i>`).join('')
}
