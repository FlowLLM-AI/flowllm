import assert from 'node:assert/strict'
import { readFileSync, readdirSync } from 'node:fs'
import test from 'node:test'
import { parse } from 'parse5'
import { parse as parseToml } from 'smol-toml'

const site = new URL('https://flowllm-ai.github.io/flowllm/')
const dist = new URL('../dist/', import.meta.url)
const read = path => readFileSync(new URL(path, dist), 'utf8')
const files = new Set(readdirSync(dist, { recursive: true }).map(file => file.replaceAll('\\', '/')))
const pages = new Map()

function textContent(node) {
  return node.value ?? node.childNodes.map(textContent).join('')
}

// Track links as the browser resolves them, including the project path on GitHub Pages.
function inspect(path) {
  const page = { path, drawer: [], groups: [], current: [], directory: [], article: new Set(), refs: [], blocks: [], inline: new Set(), sections: [], ids: new Set(), sidebar: new Set(), pager: new Set(), tabs: new Set() }
  page.shortcuts = new Set()
  const base = new URL(path, site)
  function visit(node, nav) {
    const attrs = Object.fromEntries((node.attrs ?? []).map(({ name, value }) => [name, value]))
    if (node.tagName === 'html') {
      page.lang = attrs.lang.slice(0, 2)
      page.tab = attrs['data-tab']
      assert.equal(attrs['data-theme'], 'light', path)
    }
    if (attrs.class === 'nav-inner' || attrs.class === 'tools') {
      page[attrs.class] = node.childNodes.filter(child => child.tagName)
        .map(child => child.attrs.find(attr => attr.name === 'class')?.value)
    }
    if (attrs.id === 'drawer') nav = 'drawer'
    if (node.tagName === 'nav' && (attrs.class === 'tabs' || nav === 'drawer' || attrs.class === 'sidebar')) {
      assert.ok(attrs['aria-label'], path)
    }
    if (attrs.class === 'sidebar') {
      const groups = node.childNodes.filter(child => child.tagName)
      for (const group of groups) {
        assert.equal(group.tagName, 'details', path)
        assert.equal(group.childNodes.find(child => child.tagName)?.tagName, 'summary', path)
      }
    }
    if (node.tagName === 'nav' && nav !== 'drawer') nav = attrs.class
    if (node.tagName === 'article') nav = 'article'
    if (attrs.class === 'directory') nav = 'directory'
    if (nav === 'sidebar' && node.tagName === 'details') {
      assert.ok('open' in attrs)
      page.groups.push([])
    }
    if (node.tagName === 'meta' && attrs.name === 'description') page.description = attrs.content
    if (node.tagName === 'meta' && attrs.name === 'author') page.author = attrs.content
    if (node.tagName === 'meta' && attrs.name === 'keywords') page.keywords = attrs.content
    if (node.tagName === 'h2') page.sections.push({ firstBlock: page.blocks.length, examples: [] })
    if (node.tagName === 'td' && page.sections.length) {
      const examples = page.sections.at(-1).examples
      for (const child of node.childNodes) {
        if (child.tagName === 'code') examples.push(textContent(child))
      }
    }
    if (node.tagName === 'code') {
      if (attrs['data-language']) page.blocks.push(textContent(node))
      else page.inline.add(textContent(node))
    }
    if (attrs.id) {
      assert.ok(!page.ids.has(attrs.id), `Duplicate id ${attrs.id} in ${path}`)
      page.ids.add(attrs.id)
    }
    const ref = attrs.href ?? attrs.src
    if (ref !== undefined) {
      const url = new URL(ref, base)
      if (attrs.class === 'source') page.source = url.href
      if (url.origin === site.origin) {
        assert.ok(!ref.startsWith(site.origin), `${path} leaves the local preview at ${ref}`)
        assert.ok(url.pathname.startsWith(site.pathname), `${path} points outside the project at ${ref}`)
        const to = decodeURIComponent(url.pathname.slice(site.pathname.length))
        page.refs.push([to, decodeURIComponent(url.hash.slice(1))])
        if (attrs.rel === 'alternate') page.translation = to
        if (node.tagName === 'a' && to === page.translation) assert.equal(attrs.class, 'locale', path)
        // A single reference or an inline link can explain the current example.
        const parent = node.parentNode
        if (node.tagName === 'a' && !url.hash && parent.tagName === 'p' && parent.parentNode.tagName === 'article') {
          const row = parent.childNodes
          if (row.length > 1 && row.every(child => child.tagName === 'a' || /^\s*·\s*$/.test(child.value))) {
            page.shortcuts.add(to)
          }
        }
        if (node.tagName === 'a' && attrs.class === 'locale') {
          assert.ok(attrs['aria-label'], path)
          page.switchTo = [to, attrs.hreflang]
        }
        if (node.tagName === 'a' && nav) {
          if (nav === 'directory' || nav === 'drawer') page[nav].push(to)
          else page[nav].add(to)
          if (nav === 'sidebar') {
            page.groups.at(-1).push(to)
            if (attrs['aria-current']) page.current.push(to)
          }
        }
      }
    }
    for (const child of node.childNodes ?? []) visit(child, nav)
  }
  visit(parse(read(path + 'index.html')))
  return page
}

for (const file of files) {
  if (file.endsWith('index.html')) {
    const path = file.slice(0, -'index.html'.length)
    pages.set(path, inspect(path))
  }
}

function checkTarget(path, hash, source) {
  const page = pages.get(path)
  assert.ok(page || (path && !path.endsWith('/') && files.has(path)), `${source} links to missing ${path}`)
  if (hash) assert.ok(page?.ids.has(hash), `${source} links to missing ${path}#${hash}`)
}

test('both homepages, READMEs and documentation indexes ship with working links and assets', () => {
  for (const path of ['', 'zh/', 'developers/readme/', 'zh/developers/readme/', 'start/overview/', 'zh/start/overview/']) assert.ok(pages.has(path), path)
  for (const page of pages.values()) {
    for (const [path, hash] of page.refs) checkTarget(path, hash, page.path)
  }
  for (const file of files) {
    if (!file.endsWith('.css')) continue
    for (const [, ref] of read(file).matchAll(/url\(['"]?([^'")]+)['"]?\)/g)) {
      const url = new URL(ref, new URL(file, site))
      assert.ok(files.has(url.pathname.slice(site.pathname.length)), `${file} links to missing ${ref}`)
    }
  }
})

test('site keywords and the English tagline match the Python package', () => {
  const { project } = parseToml(readFileSync(new URL('../../pyproject.toml', import.meta.url), 'utf8'))
  assert.equal(project.authors.length, 1)
  assert.equal(project.authors[0].name, 'FlowLLM AI Team')
  assert.ok(!('email' in project.authors[0]))
  for (const page of pages.values()) {
    assert.equal(page.author, project.authors[0].name, page.path)
    assert.equal(page.keywords, project.keywords.join(', '), page.path)
  }
  assert.equal(pages.get('').description, project.description)
  for (const home of ['', 'zh/']) {
    const readme = home + 'developers/readme/'
    assert.equal(pages.get(home).description, pages.get(readme).description)
    assert.ok(read(readme + 'index.html').includes('https://github.com/agentscope-ai/ReMe/tree/main/app'))
  }
})

test('SVG assets and README badges use English labels in both languages', () => {
  for (const path of files) {
    if (path.endsWith('.svg')) assert.doesNotMatch(read(path), /\p{Script=Han}/u, path)
    if (path.endsWith('.html')) {
      for (const [svg] of read(path).matchAll(/<svg\b[^>]*>[\s\S]*?<\/svg>/g)) {
        assert.doesNotMatch(svg, /\p{Script=Han}/u, path)
      }
    }
  }
  for (const file of ['README.md', 'README_ZH.md']) {
    const markdown = readFileSync(new URL('../../' + file, import.meta.url), 'utf8')
    for (const [, src] of markdown.matchAll(/<img src="(https:\/\/img\.shields\.io\/[^"]+)"/g)) {
      assert.doesNotMatch(decodeURIComponent(src), /\p{Script=Han}/u, file)
    }
  }
})

test('figures and generated artwork leave the canvas transparent', () => {
  const diagrams = [...files].filter(path => path.endsWith('.svg')).map(read)
  const inline = read('index.html').match(/<svg\b[^>]*>[\s\S]*?<\/svg>/g)
  for (const svg of [...diagrams, ...inline]) {
    const [, width, height] = svg.match(/viewBox="0 0 (\d+) (\d+)"/)
    for (const [rect] of svg.matchAll(/<rect\b[^>]*>/g)) {
      const w = rect.match(/\bwidth="(.*?)"/)?.[1]
      const h = rect.match(/\bheight="(.*?)"/)?.[1]
      assert.ok(!([width, '100%'].includes(w) && [height, '100%'].includes(h)), rect)
    }
  }
})

test('repository READMEs link to published pages, including badges hidden by the site navigation', () => {
  for (const [file, home] of [['README.md', ''], ['README_ZH.md', 'zh/']]) {
    const markdown = readFileSync(new URL('../../' + file, import.meta.url), 'utf8')
    const targets = new Set()
    for (const [, href] of markdown.matchAll(/(?:href="|\]\()([^")\s]+)/g)) {
      if (!href.startsWith(site.href)) continue
      const url = new URL(href)
      const path = url.pathname.slice(site.pathname.length)
      checkTarget(path, decodeURIComponent(url.hash.slice(1)), file)
      targets.add(path)
    }
    const readme = pages.get(home + 'developers/readme/')
    assert.ok(readme.refs.some(([path, id]) => path === home && id === 'examples'), file)
    for (const path of [home, 'developers/readme/', 'zh/developers/readme/', ...pages.get(home).directory]) {
      assert.ok(targets.has(path), `${file} is missing a link to ${site.href}${path}`)
    }
  }
})

test('contribution links use the root guide in the current language', () => {
  for (const [lang, path, file, other] of [
    ['en', 'developers/contributing/', 'CONTRIBUTING.md', 'CONTRIBUTING_ZH.md'],
    ['zh', 'zh/developers/contributing/', 'CONTRIBUTING_ZH.md', 'CONTRIBUTING.md'],
  ]) {
    const guide = pages.get(path)
    assert.equal(guide.source, 'https://github.com/FlowLLM-AI/flowllm/blob/main/' + file)
    assert.equal(pages.get(guide.translation).source, 'https://github.com/FlowLLM-AI/flowllm/blob/main/' + other)
    const markdown = readFileSync(new URL('../../' + file, import.meta.url), 'utf8')
    assert.ok(markdown.includes(`](${other})`), file)
    for (const page of pages.values()) {
      if (page.lang === lang) assert.ok(page.refs.some(([to]) => to === path), page.path)
    }
  }
})

test('install examples use pip directly and leave dependency versions to the packages', () => {
  for (const page of pages.values()) {
    for (const code of [...page.blocks, ...page.inline]) {
      assert.doesNotMatch(code, /\b(?:python[\d.]*\s+-m|uv)\s+pip\b/, page.path)
      assert.doesNotMatch(code, /\bpip install\b[^\n]*(?:==|~=|[<>]=?)\d/, page.path)
      assert.doesNotMatch(code, /\b(?:reme-ai|reme\.app|reme_app)\b/, page.path)
    }
  }
})

test('installation, service selection and verification agree across the guides', () => {
  const install = 'pip install -e . -e ./examples'
  const setup = `git clone https://github.com/FlowLLM-AI/flowllm.git\ncd flowllm\n${install}`
  const release = ['pip install flowllm\nflowllm start', 'flowllm health_check --json\nflowllm version\nflowllm help', 'flowllm daemon stop']
  const calls = ['flowdemo start', 'flowdemo greet name=Flow']
  for (const [lang, prefix] of [['en', ''], ['zh', 'zh/']]) {
    const guide = prefix + 'start/quickstart/'
    const readme = prefix + 'developers/readme/'
    const demo = prefix + 'start/flowdemo/'
    for (const path of [prefix, readme, demo, guide]) {
      const { blocks, refs } = pages.get(path)
      assert.ok(read(path + 'index.html').includes('Hello, Flow!'), path)
      assert.ok(blocks.includes('flowdemo help name=greet'), path)
      if (path !== guide) assert.ok(refs.some(([to]) => to === guide), path)
    }

    const [pypi, start] = release[0].split('\n')
    const intro = pages.get(readme).blocks
    assert.deepEqual(intro.slice(0, 5), [pypi, setup, start, calls[0], release[1]], readme)
    assert.ok(intro[5].endsWith(release[2]), readme)
    assert.equal(intro[6], calls[1], readme)
    const visible = read(readme + 'index.html').split('<details id="example-')[0]
    assert.match(visible, /<strong>[^<]*PyPI[^<]*<\/strong>/, readme)
    assert.ok(visible.includes(lang === 'en' ? 'From source' : '从源码安装'), readme)
    assert.deepEqual(pages.get(demo).blocks.slice(0, 4), ['pip install -e ./examples', install, ...calls], demo)

    const { blocks, refs, sections } = pages.get(guide)
    assert.deepEqual(blocks.slice(0, 3), release, guide)
    const entries = sections.map(s => blocks[s.firstBlock])
    assert.match(entries.pop(), /^export FLOWLLM_TOKEN=.*\ndocker compose up --build --wait\ndocker compose exec flowllm flowllm version$/)
    assert.deepEqual(entries, [release[0], setup, ...calls], guide)
    assert.ok(pages.get(readme).refs.some(([to, id]) => to === guide && id === 'docker'))
    assert.ok(refs.some(([to, id]) => to === prefix + 'reference/interfaces/' && id), guide)

    const landing = pages.get(prefix).blocks
    assert.deepEqual(landing.slice(0, 6), [...release, setup, ...calls], prefix)
    const examples = pages.get(prefix + 'reference/interfaces/').blocks
    for (const probe of ['curl --json', 'from fastmcp import Client', 'from flowdemo import FlowDemo']) {
      const code = examples.find(block => block.includes(probe))
      assert.ok(code && landing.includes(code), probe)
    }
    const stream = examples.find(code => code.startsWith('data: '))
    assert.ok(stream, 'missing greeting event')
    const event = JSON.parse(stream.slice('data: '.length))
    assert.equal(event.event, 'done')
    assert.equal(event.data.answer, 'Hello, Flow!')
    assert.equal(event.data.success, true)
    const api = read(prefix + 'reference/interfaces/index.html')
    assert.match(api, /<details id="example-\d+">\s*<summary>.*<\/summary>\s*<div class="code-block">/)
  }
})

test('each quickstart step has matching examples in the English and Chinese tables', () => {
  function examples(lang) {
    const tables = pages.get((lang === 'zh' ? 'zh/' : '') + 'start/quickstart/').sections.slice(1).map(s => [...s.examples])
    const command = `flowdemo run greet name=Flow language=${lang}`
    const index = tables[2].indexOf(command)
    assert.ok(index >= 0, command)
    assert.equal(tables[2][index + 1], lang === 'en' ? 'Hello, Flow!' : '你好，Flow！')
    tables[2].splice(index, 2)
    return tables
  }
  const en = examples('en')
  assert.deepEqual(examples('zh'), en)
  assert.ok(en[0].includes('pip install . ./examples'))
  assert.ok(en[1].includes('flowdemo start service.port=8090'))
  assert.ok(en[1].includes('FLOWDEMO_URL=http://127.0.0.1:8090 flowdemo greet name=Flow'))
  assert.ok(en[2].includes('flowdemo greet name=Flow --output greeting.txt'))
})

test('hand-written Skill examples inspect the live inputs and match both commands', () => {
  for (const lang of ['en', 'zh']) {
    const prefix = lang === 'zh' ? 'zh/' : ''
    const commands = ['flowdemo languages', 'flowdemo greet name=Flow language=' + lang]
    assert.ok(pages.get(prefix + 'guide/agents/').blocks.includes(commands.join('\n')))
    for (const command of commands) assert.ok(pages.get(prefix).blocks.includes(command))
    const guide = pages.get(prefix + 'guide/skill/')
    const skill = guide.blocks.find(block => block.startsWith('---\nname: flowdemo\n'))
    assert.ok(skill, guide.path)
    for (const command of commands) assert.ok(skill.includes(command))
    assert.ok(guide.blocks.includes('flowdemo help name=greet'))
  }
})

test('all four greeting examples use the page language', () => {
  for (const [lang, home] of [['en', ''], ['zh', 'zh/']]) {
    const readme = pages.get(home + 'developers/readme/').blocks
    const html = read(home + 'developers/readme/index.html')
    const greeting = lang === 'en' ? 'Hello, Flow!' : '你好，Flow！'
    assert.ok(html.includes(greeting))
    if (lang === 'en') assert.doesNotMatch(html, /你好|greet Flow in Chinese/)
    const start = readme.indexOf(`flowdemo greet name=Flow language=${lang}`)
    assert.ok(start >= 0)
    const examples = readme.slice(start, start + 4)
    assert.ok(examples[1].includes('FLOWDEMO_URL'))
    assert.ok(examples[2].includes('FLOWDEMO_URL') && examples[2].includes('FLOWDEMO_TOKEN'))
    for (const code of examples.slice(1, 3)) assert.equal(code.match(/"language":\s*"(\w+)"/)?.[1], lang)
    assert.ok(examples[3].includes(`language="${lang}"`))
    assert.ok(examples[1].startsWith('curl --json') && examples[1].includes('/jobs/greet'))
    assert.ok(examples[2].includes('client.call_tool("greet"'))
    assert.ok(examples[3].includes('async with FlowDemo()') && examples[3].includes('app.call("greet"'))
    const demo = pages.get(home + 'start/flowdemo/')
    assert.ok(demo.blocks.includes('flowdemo languages\n' + examples[0]), home)
    assert.ok(demo.article.has(home + 'reference/interfaces/'), home)
    assert.ok(demo.inline.has('flowdemo greet name=Flow language=fr'), home)
    assert.ok(demo.inline.has('flowdemo daemon stop'), home)
    assert.ok(pages.get(home + 'start/quickstart/').article.has(home + 'start/flowdemo/'))
  }
})

test('language switches are reciprocal and stay in the same tab', () => {
  for (const page of pages.values()) {
    const other = pages.get(page.translation)
    assert.ok(other, page.path)
    assert.deepEqual(page.switchTo, [other.path, other.lang], page.path)
    assert.notEqual(page.lang, other.lang, page.path)
    assert.equal(other.translation, page.path)
    assert.equal(other.tab, page.tab, page.path)
  }
})

test('home and docs share the same header controls in both languages', () => {
  for (const page of pages.values()) {
    assert.deepEqual(page['nav-inner'], ['brand', 'search-btn', 'tabs', 'tools'], page.path)
    assert.deepEqual(page.tools, ['locale', 'theme', 'repo', 'menu-button'], page.path)
  }
})

test('five tabs own every page, sidebar group, directory link and adjacent pair', () => {
  const groups = {
    start: [['overview','quickstart'], ['flowdemo','news','web']],
    concepts: [['architecture','steps'], ['jobs','tasks']],
    guide: [['machine'], ['agents','skill'], ['deployment','troubleshooting']],
    developers: [['first-app','embedding'], ['plugins','testing'], ['readme','contributing']],
    reference: [['interfaces'], ['configuration','builtin-jobs']],
  }
  const expected = new Set()
  for (const prefix of ['', 'zh/']) {
    const urls = Object.entries(groups).map(([tab, lists]) =>
      lists.map(list => list.map(key => prefix + tab + '/' + key + '/')))
    const home = pages.get(prefix)
    const tabs = urls.map(tab => tab[0][0])
    expected.add(prefix)
    assert.deepEqual([...home.tabs], tabs)
    assert.deepEqual(home.drawer, tabs)
    assert.deepEqual(home.directory, urls.flat(2))
    const overview = pages.get(tabs[0])
    for (const lists of urls) {
      const paths = lists.flat()
      for (const [i, path] of paths.entries()) {
        const page = pages.get(path)
        expected.add(path)
        assert.ok(overview.article.has(path) || path === overview.path, path)
        assert.deepEqual([...page.tabs], tabs, path)
        assert.deepEqual(page.drawer, [...tabs, ...paths], path)
        assert.deepEqual(page.groups, lists, path)
        assert.deepEqual([...page.sidebar], paths, path)
        assert.deepEqual([...page.pager], [paths[i-1], paths[i+1]].filter(Boolean), path)
        assert.deepEqual(page.current, [path], path)
        for (const target of [overview.path, ...page.pager]) {
          assert.ok(!page.shortcuts.has(target), `Duplicate navigation from ${page.path} to ${target}`)
        }
      }
    }
  }
  assert.deepEqual(new Set(pages.keys()), expected)
  const { project } = parseToml(readFileSync(new URL('../../pyproject.toml', import.meta.url), 'utf8'))
  assert.equal(project.urls.Documentation, site + 'start/overview/')
})

test('each language has one complete search index with valid tab filters and anchors', () => {
  for (const lang of ['en', 'zh']) {
    const file = `search/${lang}.json`
    const results = JSON.parse(read(file))
    const paths = new Set()
    for (const entry of results) {
      const [path, hash] = entry.url.split('#')
      checkTarget(path, hash, file)
      assert.equal(entry.tab, pages.get(path).tab)
      assert.ok(entry.category)
      paths.add(path)
    }
    const expected = [...pages.values()].filter(p => p.lang === lang && p.tab !== 'home')
    assert.deepEqual(paths, new Set(expected.map(p => p.path)))
  }
})

test('search targets individual examples and returns to the parent after nested examples', () => {
  for (const lang of ['en', 'zh']) {
    const index = JSON.parse(read(`search/${lang}.json`))
    const prefix = lang === 'zh' ? 'zh/' : ''
    for (const page of [...pages.values()].filter(p => p.lang === lang)) {
      const ids = [...read(page.path + 'index.html').matchAll(/<details id="([^"]+)">/g)].map(m => m[1])
      const other = read(page.translation + 'index.html')
      for (const id of ids) {
        assert.ok(other.includes(`<details id="${id}">`), page.path)
        assert.equal(index.filter(e => e.url === page.path + '#' + id && e.section).length, 1)
      }
    }
    const quickstart = prefix + 'start/quickstart/'
    const find = text => index.filter(e => e.url.startsWith(quickstart) && e.text.includes(text)).map(e => e.url)
    assert.deepEqual(find('service.token_env=DEMO_TOKEN'), [quickstart + '#example-2'])
    assert.deepEqual(find('FLOWDEMO_TOKEN'), [quickstart + '#example-2', quickstart + '#example-3'])
    assert.deepEqual(find('FLOWLLM_TOKEN'), [quickstart + '#docker'])
    assert.deepEqual(find('service.mcp.path=/tools'), [quickstart + '#example-2'])
    assert.deepEqual(find('flowdemo start config=app.yaml'), [quickstart + '#example-4'])
  }
})

test('web walkthrough uses its own workspace and the homepage traces the actual service route', () => {
  for (const prefix of ['', 'zh/']) {
    const page = pages.get(prefix + 'start/web/')
    assert.deepEqual(page.blocks, [
      'read -rs FLOWDEMO_TOKEN && export FLOWDEMO_TOKEN',
      'flowdemo start workspace.root=.flowdemo-web service.port=8091 service.web.enabled=true',
      'FLOWDEMO_URL=http://127.0.0.1:8091 flowdemo greet name=Lin language=zh',
      'flowdemo daemon stop workspace.root=.flowdemo-web',
    ])
    const form = readFileSync(new URL('../../examples/flowdemo/static/assets/demo.js', import.meta.url), 'utf8')
    const route = /fetch\("([^"]+)"/.exec(form)?.[1]
    assert.equal(route, '/jobs/greet')
    assert.ok(page.inline.has('POST ' + route))
    const home = pages.get(prefix)
    assert.ok(home.inline.has('POST /jobs/greet'))
    for (const id of ['examples','skill','request','docs']) assert.ok(home.ids.has(id))
    for (const name of ['cli','http','mcp','sdk']) {
      assert.ok(read(prefix + 'index.html').includes(`data-client="${name}"`))
      assert.ok(read(prefix + 'index.html').includes(`data-show="client" data-value="${name}"`))
    }
  }
})

test('developer examples match the application and plugin sources in both languages', () => {
  const examples = {
    'first-app': [
      'examples/flowdemo/plugins/greeting/schema/greet.py',
      'examples/flowdemo/plugins/greeting/steps/greetings.py',
      'examples/flowdemo/core/application.py',
      'examples/flowdemo/builtin/config/default.yaml',
      'examples/flowdemo/plugins/greeting/plugin.yaml',
    ],
    plugins: [
      'examples/pyproject.toml',
      'examples/pyproject.toml',
      'examples/flowdemo/plugins/news/components/counter/base.py',
      'examples/flowdemo/plugins/news/components/counter/sources.py',
      'examples/flowdemo/plugins/news/schema/report.py',
      'examples/flowdemo/plugins/news/steps/report.py',
      'examples/flowdemo/plugins/news/plugin.yaml',
    ],
  }
  for (const prefix of ['', 'zh/']) {
    for (const [topic, files] of Object.entries(examples)) {
      const { path, blocks } = pages.get(prefix + 'developers/' + topic + '/')
      for (const [index, file] of files.entries()) {
        const source = readFileSync(new URL('../../' + file, import.meta.url), 'utf8')
        assert.ok(blocks[index] && source.includes(blocks[index]), path + ' differs from ' + file)
      }
    }
  }
})

test('renaming the example preserves the public class and the maintenance runbook preserves management jobs', () => {
  for (const prefix of ['', 'zh/']) {
    const app = pages.get(prefix + 'developers/first-app/')
    assert.ok(app.inline.has('myapp/core/__init__.py'))
    assert.ok(app.blocks.some(code => code.includes('myapp config check\nmyapp start')))
    const steps = pages.get(prefix + 'guide/deployment/').blocks
    const restart = steps.find(code => code.includes('action=get_launch'))
    assert.ok(restart.split('\n').includes('flowllm daemon restart'))
    assert.ok(steps.some(code => code.includes('action=drain expected_worker_id=')))
  }
})

test('the troubleshooting guide enables machine_status before sampling and stops the service', () => {
  for (const prefix of ['', 'zh/']) {
    const { blocks, inline } = pages.get(prefix + 'guide/troubleshooting/')
    const start = blocks.indexOf('flowllm start jobs.machine_status.expose=true')
    assert.ok(start >= 0)
    assert.ok(inline.has('FLOWLLM_TOKEN'))
    assert.match(blocks[start + 1], /^flowllm machine_status .*\nflowllm daemon stop$/)
  }
})

test('both editions share runnable News commands and keep Machine private by default', () => {
  for (const prefix of ['', 'zh/']) {
    const news = pages.get(prefix + 'start/news/')
    const machine = pages.get(prefix + 'guide/machine/')
    assert.ok(news.refs.some(([file]) => file === 'figure/news.svg'))
    assert.deepEqual(JSON.parse(news.blocks.find(code => code.startsWith('{'))), { A: 2, B: 1 })
    for (const command of ['flowdemo start \'plugins=["greeting","news"]\'', 'flowdemo news_report \'sources=["A","B","A"]\'']) {
      assert.ok(news.blocks.includes(command))
      assert.ok(pages.get(prefix).blocks.includes(command))
    }
    assert.ok(news.blocks.includes('flowllm start \'plugins=["machine","news"]\''))
    assert.ok(machine.blocks.includes('flowllm start jobs.machine_status.expose=true'))
    assert.ok(machine.blocks.at(-1).endsWith('flowllm daemon stop'))
  }
})

test('each guide links its Markdown and an implementation, config or test', () => {
  for (const page of pages.values()) {
    if (page.tab === 'home') continue
    const html = read(page.path + 'index.html')
    assert.match(html, /class="implementation" href="https:\/\/github.com\//, page.path)
    assert.match(page.source, /\.md$/, page.path)
  }
})

test('the overview remains usable without animation and never calls out to other files', () => {
  const figure = read('figure/flowllm-design-animated.svg')
  assert.match(figure, /aria-labelledby="title desc"/)
  assert.match(figure, /prefers-reduced-motion:no-preference/)
  assert.match(figure, /prefers-color-scheme:dark/)
  assert.doesNotMatch(figure, /<(script|image|foreignObject)\b|href="(?!#)/)
  for (const name of ['FlowDemo', 'GreetStep', 'LocalGreeter', 'Hello, Flow!', '/jobs/greet', '/mcp']) {
    assert.ok(figure.includes(name), name)
  }
  for (const prefix of ['', 'zh/']) {
    for (const path of ['developers/readme/', 'start/flowdemo/', 'start/overview/']) {
      assert.ok(pages.get(prefix + path).refs.some(([file]) => file === 'figure/flowllm-design-animated.svg'))
    }
  }
})
