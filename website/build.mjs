import { cpSync, existsSync, mkdirSync, readFileSync, readdirSync, rmSync, statSync, writeFileSync } from 'node:fs'
import { dirname, join, normalize, relative } from 'node:path/posix'
import { fileURLToPath } from 'node:url'
import MarkdownIt from 'markdown-it'
import Slugger from 'github-slugger'
import { parse as parseToml } from 'smol-toml'
import { codeBlock, repo } from './ui.mjs'
import { renderPage } from './pages.mjs'
import { chip, waves } from './art.mjs'

process.chdir(fileURLToPath(new URL('../', import.meta.url)))
const out = 'website/dist'
const read = file => readFileSync(file, 'utf8')
function write(file, source) {
  mkdirSync(dirname(join(out, file)), { recursive: true })
  writeFileSync(join(out, file), source)
}

const version = read('flowllm/_version.py').match(/__version__\s*=\s*["']([\d.]+)["']/)[1]
const { project } = parseToml(read('pyproject.toml'))
const author = project.authors.map(person => person.name).join(', ')
const keywords = project.keywords.join(', ')
const python = project['requires-python'].replace(/^>=(\d+(?:\.\d+)*)$/, '$1+')
const logo = read('docs/figure/logo.svg')
const mark = logo.slice(0, logo.indexOf('</g>') + 4)
  .replace('width="624"', 'width="136"').replace('624 128', '136 128') + '</svg>'

rmSync(out, { recursive: true, force: true })
cpSync('website/assets', out + '/assets', { recursive: true })
cpSync('docs/figure', out + '/figure', { recursive: true, filter: file => !file.includes('.') || file.endsWith('.svg') })
write('assets/mark.svg', mark)
write('assets/waves.svg', waves())
for (const font of ['geist', 'space-grotesk', 'jetbrains-mono']) {
  const variable = font !== 'jetbrains-mono'
  const dir = `website/node_modules/@fontsource${variable ? '-variable' : ''}/${font}`
  cpSync(`${dir}/files/${font}-latin-${variable ? 'wght' : '400'}-normal.woff2`, `${out}/assets/${font}.woff2`)
  cpSync(dir + '/LICENSE', `${out}/assets/${font}-LICENSE.txt`)
}

const sources = new Map()
const pages = []

// The website supplies its own pager. Preserve source links in the Markdown footer.
function articleBody(markdown) {
  const parts = markdown.trimEnd().split('\n\n')
  const links = parts.at(-1).split(' · ')
  if (links.length > 1 && links.every(link => /^(?:[^\n]*→ )?\[[^\]]+\]\([^)]+\)$/.test(link))) {
    parts.pop()
    parts.push(links.filter(link => !link.endsWith('.md)')).join(' · '))
  }
  return parts.join('\n\n')
}

for (const lang of ['en', 'zh']) {
  const t = (en, zh) => lang === 'en' ? en : zh
  const home = t('', 'zh/')
  const folder = 'docs/' + lang + '/'
  const files = readdirSync(folder, { recursive: true }).filter(file => file.endsWith('.md')).sort()
  const section = name => files.filter(file => file.startsWith(name + '/'))
  const suffix = t('.md', '_ZH.md')
  const projectFiles = {
    readme: 'README' + suffix,
    flowdemo: 'flowdemo/README' + suffix,
    contributing: 'CONTRIBUTING' + suffix,
  }
  // Each file has exactly one owner. Navigation, search and pagination use this same grouping.
  const tabs = [
    ['start', t('Get started', '快速入门'), section('getting-started')],
    ['guides', t('Guides', '开发指南'), ['architecture.md', 'guides/01-steps.md', 'guides/02-jobs.md', 'guides/03-tasks.md']],
    ['integrations', t('Integrations', '集成'), ['guides/04-embedding.md', 'guides/05-plugins.md']],
    ['reference', t('Reference', '参考手册'), section('reference')],
    ['operations', t('Operations', '部署运维'), section('operations')],
    ['project', t('Project', '项目'), ['readme', 'flowdemo', 'index.md', 'contributing']],
  ]

  function add(key, url, file, tab, group) {
    const page = { lang, t, key, url, file, tab, group, version, author, keywords, python, root: '../'.repeat(url.split('/').length - 1) }
    if (file) {
      if (sources.has(file)) throw Error('Duplicate tab entry for ' + file)
      const content = read(file)
      if (key === 'readme') {
        page.title = 'README'
        // Replace the repository badges with the site navigation. Keep the original introduction.
        page.tagline = content.match(/<strong>([^<]+)<\/strong>/)?.[1].trim()
        if (!page.tagline) throw Error('Missing tagline in ' + file)
        page.body = page.tagline + '\n\n' +
          content.slice(content.indexOf('## ')).replace(/<img src="([^"]+)"[^>]+alt="([^"]+)">/g, '![$2]($1)')
      } else {
        const [header, body] = content.split(/\n\s*\[(?:中文|简体中文|English)\]\([^)]+\)\s*\n/)
        if (!body || !/^# .+$/.test(header)) throw Error('Check title and language link in ' + file)
        page.title = header.slice(2)
        page.body = key === 'flowdemo' ? body : articleBody(body)
      }
      sources.set(file, page)
    } else {
      page.title = t('Home', '首页')
      page.illustration = chip(mark)
    }
    pages.push(page)
  }
  add('home', home, null, 'home', t('Home', '首页'))
  for (const [tab, group, entries] of tabs) {
    for (const key of entries) {
      if (projectFiles[key]) {
        add(key, home + key + '/', projectFiles[key], tab, group)
        continue
      }
      const url = key === 'index.md' ? folder : folder + key.slice(0, -3) + '/'
      add(key, url, folder + key, tab, group)
    }
  }
  for (const key of files) if (!sources.has(folder + key)) throw Error('Missing navigation for ' + key)

  // Keep old README links, including the clone badge fragment, working on GitHub Pages.
  const previous = folder + 'contributing/'
  const target = relative(previous, sources.get(projectFiles.contributing).url) + '/'
  write(previous + 'index.html', `<!doctype html>
<html lang="${lang}"><head>
  <meta charset="utf-8">
  <title>${t('Contributing', '开发与贡献')} · FlowLLM</title>
  <link rel="canonical" href="${target}">
  <script>location.replace("${target}" + location.search + location.hash)</script>
  <noscript><meta http-equiv="refresh" content="0; url=${target}"></noscript>
</head><body><a href="${target}">${t('Contributing', '开发与贡献')}</a></body></html>\n`)
}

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
  const local = path.replace(/^https:\/\/(?:github.com\/flowllm-ai\/flowllm\/(?:blob|tree)|raw.githubusercontent.com\/flowllm-ai\/flowllm)\/main\//i, '')
  if (/^(?:\w+:|\/\/)/.test(local)) return url
  const file = path ? normalize(local === path ? join(dirname(page.file), local) : local) : page.file
  const target = sources.get(file)
  if (target) return pageLink(target)
  if (!existsSync(file) || file.startsWith('..')) throw Error(`${page.file} links to missing ${file}`)
  if (file.startsWith('docs/figure/')) return page.root + file.slice(5) + suffix
  return `${repo}/${statSync(file).isDirectory() ? 'tree' : 'blob'}/main/${file}${suffix}`
}

const samples = { en: {}, zh: {} }
const example = /^<!-- example (\w+) -->\s*$/
const md = new MarkdownIt({ html: true }).disable('html_inline')
// Keep the collapsible API examples without accepting arbitrary HTML in guides.
md.renderer.rules.html_block = (tokens, i) => {
  const html = tokens[i].content
  if (example.test(html)) return ''
  if (/<(?!\/?(?:details|summary|code)>)/.test(html)) throw Error('Unexpected HTML in documentation')
  return html
}
md.renderer.rules.fence = (tokens, i, options, env) => codeBlock(tokens[i].content, tokens[i].info, env.t)
md.renderer.rules.table_open = () => '<div class="table-wrap"><table>'
md.renderer.rules.table_close = () => '</table></div>'
function parse(page) {
  const slugger = new Slugger()
  const tokens = md.parse(page.body, page)
  page.toc = []
  page.anchors = []
  page.search = [{ title: page.title, section: '', url: page.url, text: '' }]
  for (const [i, token] of tokens.entries()) {
    if (token.type === 'html_block' && example.test(token.content)) {
      const [, name] = token.content.match(example)
      const block = tokens[i + 1]
      if (block?.type !== 'fence' || name in samples[page.lang]) throw Error('Invalid example ' + name + ' in ' + page.file)
      samples[page.lang][name] = block.content.trimEnd()
    }
    if (token.type === 'heading_open') {
      const title = tokens[i + 1].children.map(item => item.content).join('')
      const id = slugger.slug(title)
      token.attrSet('id', id)
      page.toc.push({ title, id, tag: token.tag })
      page.search.push({ title: page.title, section: title, url: page.url + '#' + id, text: '' })
    }
    for (const child of token.children ?? []) {
      const attr = child.type === 'image' ? 'src' : 'href'
      const url = child.attrGet(attr)
      if (url) child.attrSet(attr, destination(page, url))
    }
    if (token.type === 'inline' && tokens[i - 1]?.type !== 'heading_open') {
      page.search.at(-1).text += token.children.map(child => child.content).join('') + ' '
    }
    if (token.type === 'fence') page.search.at(-1).text += token.content + ' '
  }
  page.article = md.renderer.render(tokens, md.options, page)
}
for (const page of sources.values()) parse(page)
for (const page of pages) {
  const peers = pages.filter(p => p.lang === page.lang)
  if (!page.file) {
    const demo = samples[page.lang]
    for (const name of ['setup', 'start', 'run', 'tool', 'http', 'mcp', 'sdk', 'response', 'build', 'excerpt']) {
      if (!demo[name]) throw Error('Missing ' + page.lang + ' example ' + name)
    }
    const { answer, metadata } = JSON.parse(demo.response)
    const step = demo.tool.match(/class (\w+)\(BaseStep\)/)?.[1]
    const cli = demo.start.match(/^([\w-]+) start(?: |$)/m)?.[1]
    if (!step || !cli || !demo.run.includes(cli + ' ' + metadata.job + ' ')) {
      throw Error('Inconsistent greeting examples')
    }
    page.demo = { ...demo, step, answer, job: metadata.job, cli,
      guide: peers.find(p => p.key === 'getting-started/02-first-app.md'),
      preview: new MarkdownIt().render(demo.excerpt) }
  }
  const other = pages.find(p => p.lang !== page.lang && p.key === page.key)
  if (!other || other.tab !== page.tab) throw Error('Missing translation for ' + page.file)
  for (const { target, anchor } of page.anchors ?? []) {
    if (!target.toc.some(h => h.id === decodeURIComponent(anchor))) throw Error(`Missing ${target.file}#${anchor}`)
  }
  const section = peers.filter(p => p.tab === page.tab)
  if (page === section[0]) {
    const scope = page.file ? section : peers
    write(`search/${page.lang}/${page.tab}.json`, JSON.stringify(scope.flatMap(p => p.search ?? [])))
  }
  write(page.url + 'index.html', renderPage(page, peers, other))
}
console.log(`Built ${pages.length} pages in ${out}`)
