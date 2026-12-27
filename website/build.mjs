import { cpSync, existsSync, mkdirSync, readFileSync, readdirSync, rmSync, statSync, writeFileSync } from 'node:fs'
import { dirname, join, normalize } from 'node:path/posix'
import { fileURLToPath } from 'node:url'
import MarkdownIt from 'markdown-it'
import Slugger from 'github-slugger'
import { parse as parseToml } from 'smol-toml'
import { codeBlock, repo } from './ui.mjs'
import { renderPage } from './pages.mjs'
import { navigation } from './navigation.mjs'
import { brand } from './art.mjs'

process.chdir(fileURLToPath(new URL('../', import.meta.url)))
const out = 'website/dist'
const read = file => readFileSync(file, 'utf8')
function write(file, source) {
  mkdirSync(dirname(join(out, file)), { recursive: true })
  writeFileSync(join(out, file), source)
}

const version = read('flowllm/_version.py').match(/__version__\s*=\s*["']([\w.+-]+)["']/)[1]
const { project } = parseToml(read('pyproject.toml'))
const author = project.authors.map(person => person.name).join(', ')
const keywords = project.keywords.join(', ')
const python = project['requires-python'].replace(/^>=(\d+(?:\.\d+)*)$/, '$1+')
const { mark, illustration } = brand(read('docs/figure/logo.svg'))

rmSync(out, { recursive: true, force: true })
cpSync('website/assets', out + '/assets', { recursive: true })
cpSync('docs/figure', out + '/figure', { recursive: true, filter: file => !file.includes('.') || file.endsWith('.svg') })
write('assets/mark.svg', mark)
for (const font of ['geist', 'space-grotesk', 'jetbrains-mono']) {
  const variable = font !== 'jetbrains-mono'
  const dir = `website/node_modules/@fontsource${variable ? '-variable' : ''}/${font}`
  cpSync(`${dir}/files/${font}-latin-${variable ? 'wght' : '400'}-normal.woff2`, `${out}/assets/${font}.woff2`)
  cpSync(dir + '/LICENSE', `${out}/assets/${font}-LICENSE.txt`)
}

const sources = new Map()
const sites = new Map()

function article(file, key) {
  const content = read(file)
  if (key === 'readme') {
    // Repository badges are replaced by the site navigation.
    const tagline = content.match(/<strong>([^<]+)<\/strong>/)?.[1].trim()
    if (!tagline) throw Error('Missing tagline in ' + file)
    const body = content.slice(content.indexOf('## ')).replace(/<img src="([^"]+)"[^>]+alt="([^"]+)">/g, '![$2]($1)')
    return { title: 'README', tagline, body: tagline + '\n\n' + body }
  }
  const match = content.match(/^# (.+)\n\s*\[(?:中文|简体中文|English)\]\(([^)]+)\)\s*\n/)
  if (!match) throw Error('Check title and language link in ' + file)
  return { title: match[1], translation: join(dirname(file), match[2]), body: content.slice(match[0].length) }
}

for (const lang of ['en', 'zh']) {
  const t = (en, zh) => lang === 'en' ? en : zh
  const prefix = t('', 'zh/')
  const folder = `docs/${lang}/`
  const suffix = t('.md', '_ZH.md')
  const mirrors = {
    overview: folder + 'index.md',
    readme: 'README' + suffix,
    flowdemo: 'examples/README' + suffix,
    contributing: 'CONTRIBUTING' + suffix,
  }
  const home = { key: 'home', tab: 'home', url: prefix, illustration, version, python }
  const pages = new Map([['home', home]])
  const { tabs, labels } = navigation(t)
  for (const tab of tabs) {
    for (const group of tab.groups) {
      for (const key of group.keys) {
        const path = tab.id + '/' + key
        const file = mirrors[key] ?? folder + path + '.md'
        if (sources.has(file) || pages.has(key)) throw Error('Duplicate navigation entry for ' + file)
        const doc = article(file, key)
        const page = { ...doc, key, file, lang, t, url: prefix + path + '/', label: labels[key] ?? doc.title,
          tab: tab.id, section: tab.title, group: group.title }
        pages.set(key, page)
        sources.set(file, page)
      }
    }
  }
  for (const entry of readdirSync(folder, { recursive: true })) {
    const file = entry.replaceAll('\\', '/')
    if (file.endsWith('.md') && !sources.has(folder + file)) throw Error('Missing navigation for ' + file)
  }
  sites.set(lang, { lang, t, tabs, pages, home, author, keywords })
}

const pages = [...sites.values()].flatMap(site => [...site.pages.values()])
for (const page of pages) page.root = '../'.repeat(page.url.split('/').length - 1)

// Keep public README links inside the current build, including in local previews.
const published = new Map(pages.map(page => [project.urls.Homepage + page.url, page]))
function destination(page, url) {
  const path = url.split(/[?#]/, 1)[0]
  const suffix = url.slice(path.length)
  const anchor = suffix.split('#')[1]
  function pageLink(target) {
    // Landing page IDs come from the HTML template and are checked in the rendered site tests.
    if (anchor && target.file) page.anchors.push({ target, anchor })
    return page.root + (target.url || './') + suffix
  }
  if (path.startsWith(project.urls.Homepage)) {
    const target = published.get(path)
    if (!target) throw Error(`${page.file} links to missing ${path}`)
    return pageLink(target)
  }
  const local = path.replace(/^https:\/\/(?:github\.com\/flowllm-ai\/flowllm\/(?:blob|tree)|raw\.githubusercontent\.com\/flowllm-ai\/flowllm)\/main\//i, '')
  if (/^(?:\w+:|\/\/)/.test(local)) return url
  const file = path ? normalize(local === path ? join(dirname(page.file), local) : local) : page.file
  const target = sources.get(file)
  if (target) return pageLink(target)
  if (!existsSync(file) || file.startsWith('..')) throw Error(`${page.file} links to missing ${file}`)
  if (file.startsWith('docs/figure/')) return page.root + file.slice(5) + suffix
  return `${repo}/${statSync(file).isDirectory() ? 'tree' : 'blob'}/main/${file}${suffix}`
}

// Each guide points to the implementation or check a reader can inspect next.
const implementations = {
  overview: 'flowllm/core/application.py',
  quickstart: 'pyproject.toml',
  flowdemo: 'examples/flowdemo/core/application.py',
  news: 'examples/flowdemo/plugins/news/steps/report.py',
  web: 'examples/flowdemo/static/assets/demo.js',
  architecture: 'examples/flowdemo/builtin/config/default.yaml',
  steps: 'examples/flowdemo/core/components/greeter.py',
  jobs: 'examples/flowdemo/core/steps/greetings.py',
  machine: 'flowllm/plugins/machine/components/local.py',
  skill: 'examples/flowdemo/core/steps/greetings.py',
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

const samples = { en: {}, zh: {} }
const example = /^<!-- example (\w+) -->\s*$/
const md = new MarkdownIt({ html: true }).disable('html_inline')
// Add search anchors only after validating the original markup.
md.renderer.rules.html_block = (tokens, i) => {
  const html = tokens[i].content
  if (example.test(html)) return ''
  if (/<(?!\/?(?:details|summary|code)>)/.test(html)) throw Error('Unexpected HTML in documentation')
  if (tokens[i].meta?.detailId) return html.replace('<details>', `<details id="${tokens[i].meta.detailId}">`)
  return html
}
md.renderer.rules.fence = (tokens, i, options, env) => codeBlock(tokens[i].content, tokens[i].info, env.t)
md.renderer.rules.table_open = () => '<div class="table-wrap"><table>'
md.renderer.rules.table_close = () => '</table></div>'
function parse(page) {
  const implementation = implementations[page.key]
  if (implementation) {
    if (!existsSync(implementation)) throw Error('Missing implementation ' + implementation)
    page.implementation = { label: implementation, url: repo + '/blob/main/' + implementation }
  } else if (page.key === 'tasks') {
    const runner = page.body.match(/https:\/\/github\.com\/agentscope-ai\/ReMe\/blob\/[^/]+\/reme\/app\/task\/runner\.py/)
    if (!runner) throw Error('Missing link to the shared task runner in ' + page.file)
    page.implementation = { label: 'reme/app/task/runner.py', url: runner[0] }
  }
  const slugger = new Slugger()
  const tokens = md.parse(page.body, page)
  page.toc = []
  page.anchors = []
  page.search = []
  function section(title, id) {
    const entry = { title: page.title, section: title, url: id ? page.url + '#' + id : page.url, text: '' }
    page.search.push(entry)
    return entry
  }
  let current = section('', '')
  let detailCount = 0
  const parents = []
  for (const [i, token] of tokens.entries()) {
    if (token.type === 'html_block' && example.test(token.content)) {
      const [, name] = token.content.match(example)
      const block = tokens[i + 1]
      if (block?.type !== 'fence' || name in samples[page.lang]) throw Error('Invalid example ' + name + ' in ' + page.file)
      samples[page.lang][name] = block.content.trimEnd()
    } else if (token.type === 'html_block') {
      const summary = token.content.match(/^<details>\s*<summary>(.+)<\/summary>\s*$/)
      if (summary) {
        parents.push(current)
        const detailId = 'example-' + ++detailCount
        token.meta = { detailId }
        current = section(summary[1].replace(/<\/?code>/g, ''), detailId)
      } else if (token.content.trim() === '</details>' && parents.length) {
        current = parents.pop()
      } else {
        throw Error('Check details and summary in ' + page.file)
      }
    }
    if (token.type === 'heading_open') {
      const title = tokens[i + 1].children.map(item => item.content).join('')
      const id = slugger.slug(title)
      token.attrSet('id', id)
      page.toc.push({ title, id, tag: token.tag })
      current = section(title, id)
    }
    for (const child of token.children ?? []) {
      const attr = child.type === 'image' ? 'src' : 'href'
      const url = child.attrGet(attr)
      if (url) child.attrSet(attr, destination(page, url))
    }
    if (token.type === 'inline' && tokens[i - 1]?.type !== 'heading_open') {
      current.text += token.children.map(child => child.content).join('') + ' '
    }
    if (token.type === 'fence') current.text += token.content + ' '
  }
  if (parents.length) throw Error('Unclosed details in ' + page.file)
  page.article = md.renderer.render(tokens, md.options, page)
}
for (const page of sources.values()) parse(page)
for (const site of sites.values()) {
  const { lang, pages, home } = site
  const demo = samples[lang]
  for (const name of ['release', 'verify', 'stop', 'newsStart', 'newsCall', 'newsResult', 'setup', 'start', 'run', 'tool', 'http', 'mcp', 'sdk', 'response', 'inspect', 'excerpt', 'agent']) {
    if (!demo[name]) throw Error('Missing ' + lang + ' example ' + name)
  }
  const { answer, metadata } = JSON.parse(demo.response)
  const step = demo.tool.match(/class (\w+)\(BaseStep\)/)?.[1]
  const cli = demo.start.match(/^([\w-]+) start(?: |$)/m)?.[1]
  if (!step || !cli || !demo.run.includes(cli + ' ' + metadata.job + ' ')) throw Error('Inconsistent greeting examples')
  home.demo = { ...demo, step, answer, job: metadata.job, cli, preview: new MarkdownIt().render(demo.excerpt.replace(/^---\n[\s\S]*?\n---\n/, '')) }

  const other = sites.get(lang === 'en' ? 'zh' : 'en')
  const index = []
  for (const page of pages.values()) {
    const translated = other.pages.get(page.key)
    if (!translated || (page.translation && page.translation !== translated.file)) {
      throw Error('Check translation for ' + page.file)
    }
    for (const { target, anchor } of page.anchors ?? []) {
      if (!target.toc.some(h => h.id === decodeURIComponent(anchor))) throw Error(`Missing ${target.file}#${anchor}`)
    }
    for (const entry of page.search ?? []) index.push({ ...entry, tab: page.tab, category: page.section })
    write(page.url + 'index.html', renderPage(page, site, translated))
  }
  write(`search/${lang}.json`, JSON.stringify(index))
}
console.log(`Built ${pages.length} pages in ${out}`)
