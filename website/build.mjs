import { buildSite, renderMarkdown, chip } from '@flowllm-ai/docs'
import { navigation } from './navigation.mjs'
import { landing } from './landing.mjs'

// Each guide points to the implementation or check a reader can inspect next.
const implementations = {
  overview: 'flowllm/core/application.py',
  quickstart: 'pyproject.toml',
  flowdemo: 'examples/flowdemo/core/application.py',
  news: 'examples/flowdemo/plugins/news/steps/report.py',
  web: 'examples/flowdemo/static/assets/demo.js',
  architecture: 'examples/flowdemo/builtin/config/default.yaml',
  steps: 'examples/flowdemo/plugins/greeting/components/greeter/local.py',
  jobs: 'examples/flowdemo/plugins/greeting/steps/greetings.py',
  machine: 'flowllm/plugins/machine/components/machine/local.py',
  skill: 'examples/flowdemo/plugins/greeting/steps/greetings.py',
  agents: 'tests/integration/test_flowdemo.py',
  deployment: 'flowllm/builtin/config/default.yaml',
  troubleshooting: 'tests/integration/test_flowllm.py',
  'first-app': 'examples/flowdemo/core/application.py',
  embedding: 'tests/integration/test_flowdemo.py',
  plugins: 'examples/flowdemo/plugins/news/plugin.yaml',
  testing: 'tests/integration/test_flowdemo.py',
  readme: 'flowllm/core/application.py',
  contributing: '.github/workflows/ci-python-tests.yml',
  interfaces: 'tests/integration/test_flowdemo.py',
  configuration: 'examples/flowdemo/builtin/config/default.yaml',
  'builtin-jobs': 'flowllm/plugins/machine/plugin.yaml',
}

function setupDemo({ lang, pages, home }) {
  const demo = {}
  for (const page of pages.values()) {
    for (const [name, text] of Object.entries(page.examples ?? {})) {
      if (name in demo) throw Error('Duplicate example ' + name)
      demo[name] = text
    }
  }
  for (const name of ['release', 'verify', 'stop', 'newsStart', 'newsCall', 'newsResult', 'setup', 'start', 'run', 'tool', 'http', 'mcp', 'sdk', 'response', 'inspect', 'excerpt', 'agent']) {
    if (!demo[name]) throw Error('Missing ' + lang + ' example ' + name)
  }
  const { answer, metadata } = JSON.parse(demo.response)
  const step = demo.tool.match(/class (\w+)\(BaseStep\)/)?.[1]
  const cli = demo.start.match(/^([\w-]+) start(?: |$)/m)?.[1]
  if (!step || !cli || !demo.run.includes(cli + ' ' + metadata.job + ' ')) throw Error('Inconsistent greeting examples')
  home.demo = { ...demo, step, answer, job: metadata.job, cli, preview: renderMarkdown(demo.excerpt.replace(/^---\n[\s\S]*?\n---\n/, '')) }
}

buildSite(new URL('../', import.meta.url), {
  name: 'FlowLLM',
  repo: 'https://github.com/FlowLLM-AI/flowllm',
  themeKey: 'flowllm-theme',
  title: t => t('Python application framework and developer guide', 'Python 应用框架与开发手册'),
  navigation, landing,
  footer: t => [['overview', t('Docs', '文档')], ['flowdemo', 'FlowDemo'], ['readme', 'README'], ['contributing', t('Contributing', '参与贡献')]],
  prepare({ read, copy, write }) {
    const version = read('flowllm/_version.py').match(/__version__\s*=\s*["']([\w.+-]+)["']/)[1]
    const logo = read('docs/figure/logo.svg')
    const mark = logo.slice(0, logo.indexOf('</g>') + 4)
      .replace('width="624"', 'width="136"').replace('624 128', '136 128') + '</svg>'
    copy('docs/figure', 'figure')
    write('assets/mark.svg', mark)
    return { version, illustration: chip(mark) }
  },
  route({ key, tab, t, prefix, folder }) {
    const suffix = t('.md', '_ZH.md')
    const mirrors = {
      overview: folder + 'index.md',
      readme: 'README' + suffix,
      flowdemo: 'examples/README' + suffix,
      contributing: 'CONTRIBUTING' + suffix,
    }
    const path = tab + '/' + key
    return { file: mirrors[key] ?? folder + path + '.md', url: prefix + path + '/' }
  },
  implementation(page) {
    if (page.key !== 'tasks') return implementations[page.key]
    const runner = page.body.match(/https:\/\/github\.com\/agentscope-ai\/ReMe\/blob\/[^/]+\/(app\/src\/task\/runner\.py)/)
    if (!runner) throw Error('Missing link to the shared task runner in ' + page.file)
    return { label: runner[1], url: runner[0] }
  },
  beforeRender: setupDemo,
})
