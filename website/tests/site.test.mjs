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
const redirects = new Map([
  ['docs/en/contributing/', 'contributing/'],
  ['docs/zh/contributing/', 'zh/contributing/'],
])

function textContent(node) {
  return node.value ?? node.childNodes.map(textContent).join('')
}

// Track links as the browser resolves them, including the project path on GitHub Pages.
function inspect(path) {
  const page = { path, refs: [], blocks: [], inline: new Set(), sections: [], ids: new Set(), sidebar: new Set(), pager: new Set(), tabs: new Set() }
  const base = new URL(path, site)
  function visit(node, nav) {
    const attrs = Object.fromEntries((node.attrs ?? []).map(({ name, value }) => [name, value]))
    if (node.tagName === 'html') {
      page.lang = attrs.lang.slice(0, 2)
      page.tab = attrs['data-tab']
      assert.equal(attrs['data-theme'], 'light', path)
    }
    if (node.tagName === 'nav') nav = attrs.class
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
        if (node.tagName === 'a' && attrs.class === 'locale') {
          assert.ok(attrs['aria-label'], path)
          page.switchTo = [to, attrs.hreflang]
        }
        if (node.tagName === 'a' && nav) page[nav].add(to)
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
    if (redirects.has(path)) continue
    pages.set(path, inspect(path))
  }
}

function checkTarget(path, hash, source) {
  const page = pages.get(path)
  assert.ok(page || (path && !path.endsWith('/') && files.has(path)), `${source} links to missing ${path}`)
  if (hash) assert.ok(page?.ids.has(hash), `${source} links to missing ${path}#${hash}`)
}

test('both homepages, READMEs and documentation indexes ship with working links and assets', () => {
  for (const path of ['', 'zh/', 'readme/', 'zh/readme/', 'docs/en/', 'docs/zh/']) assert.ok(pages.has(path), path)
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
    assert.equal(pages.get(home).description, pages.get(home + 'readme/').description)
  }
})

test('repository READMEs link to published pages, including badges hidden by the site navigation', () => {
  for (const [file, lang, home] of [['README.md', 'en', ''], ['README_ZH.md', 'zh', 'zh/']]) {
    const markdown = readFileSync(new URL('../../' + file, import.meta.url), 'utf8')
    const targets = new Set()
    for (const [, href] of markdown.matchAll(/(?:href="|\]\()([^")\s]+)/g)) {
      if (!href.startsWith(site.href)) continue
      const url = new URL(href)
      const path = url.pathname.slice(site.pathname.length)
      checkTarget(path, decodeURIComponent(url.hash.slice(1)), file)
      targets.add(path)
    }
    const readme = pages.get(home + 'readme/')
    assert.ok(readme.refs.some(([path, id]) => path === home && id === 'examples'), file)
    for (const path of [home, 'readme/', 'zh/readme/', home + 'flowdemo/', home + 'contributing/', `docs/${lang}/`, `docs/${lang}/getting-started/03-skill/`]) {
      assert.ok(targets.has(path), `${file} is missing a link to ${site.href}${path}`)
    }
  }
})

test('contribution links use the root guide in the current language', () => {
  for (const [lang, path, file, other] of [
    ['en', 'contributing/', 'CONTRIBUTING.md', 'CONTRIBUTING_ZH.md'],
    ['zh', 'zh/contributing/', 'CONTRIBUTING_ZH.md', 'CONTRIBUTING.md'],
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

test('old contribution URLs preserve the language, query and fragment', () => {
  for (const [from, to] of redirects) {
    const html = read(from + 'index.html')
    const target = html.match(/<link rel="canonical" href="([^"]+)">/)[1]
    assert.equal(new URL(target, new URL(from, site)).href, new URL(to, site).href)
    assert.ok(html.includes(`location.replace("${target}" + location.search + location.hash)`))
    assert.ok(html.includes(`http-equiv="refresh" content="0; url=${target}"`))
  }
})

test('quickstarts install FlowDemo, start it with defaults and call greet', () => {
  const install = 'pip install -e . -e ./flowdemo'
  const setup = 'git clone https://github.com/FlowLLM-AI/flowllm.git\ncd flowllm\n' + install
  const calls = ['flowdemo start', 'flowdemo greet name=Flow']
  for (const [lang, prefix] of [['en', ''], ['zh', 'zh/']]) {
    const guide = `docs/${lang}/getting-started/01-quickstart/`
    for (const path of [prefix, prefix + 'readme/', prefix + 'flowdemo/', guide]) {
      const { blocks, refs, sections } = pages.get(path)
      if (path === guide) {
        assert.deepEqual(sections.map(s => blocks[s.firstBlock]), [setup, ...calls], path)
        assert.ok(refs.some(([to, id]) => to === `docs/${lang}/reference/01-api/` && id), path)
      } else {
        const first = path === prefix + 'flowdemo/' ? install : setup
        const start = blocks.indexOf(first)
        assert.deepEqual(blocks.slice(start, start + 3), [first, ...calls], path)
        assert.ok(refs.some(([to]) => to === guide), path)
      }
      assert.ok(read(path + 'index.html').includes('Hello, Flow!'), path)
      assert.ok(blocks.includes(`flowdemo build_skill language=${lang} --output skills/flowdemo/SKILL.md`), path)
    }
    const landing = pages.get(prefix).blocks
    const examples = pages.get(`docs/${lang}/reference/01-api/`).blocks
    for (const probe of ['curl --json', 'from fastmcp import Client', 'from flowdemo import FlowDemo']) {
      const code = examples.find(block => block.includes(probe))
      assert.ok(code && landing.includes(code), probe)
    }
    const api = read('docs/' + lang + '/reference/01-api/index.html')
    assert.match(api, /<details>\s*<summary>.*<\/summary>\s*<div class="code-block">/)
  }
})

test('each quickstart step has matching examples in the English and Chinese tables', () => {
  function examples(lang) {
    const tables = pages.get(`docs/${lang}/getting-started/01-quickstart/`).sections.map(s => [...s.examples])
    const command = `flowdemo start job=greet name=Flow language=${lang}`
    const index = tables[2].indexOf(command)
    assert.ok(index >= 0, command)
    assert.equal(tables[2][index + 1], lang === 'en' ? 'Hello, Flow!' : '你好，Flow！')
    tables[2].splice(index, 2)
    return tables
  }
  const en = examples('en')
  assert.deepEqual(examples('zh'), en)
  assert.ok(en[0].includes('pip install . ./flowdemo'))
  assert.ok(en[1].includes('flowdemo start service.port=8090'))
  assert.ok(en[1].includes('FLOWLLM_URL=http://127.0.0.1:8090 flowdemo greet name=Flow'))
  assert.ok(en[2].includes('flowdemo greet name=Flow --output greeting.txt'))
})

test('skill examples generate a guide in the page language', () => {
  for (const lang of ['en', 'zh']) {
    const guide = pages.get(`docs/${lang}/getting-started/03-skill/`)
    const config = pages.get(`docs/${lang}/reference/02-configuration/`)
    const jobs = pages.get(`docs/${lang}/reference/03-builtin-jobs/`)
    assert.ok(guide.inline.has(`flowdemo build_skill language=${lang} --output SKILL.md`), guide.path)
    assert.ok(guide.inline.has(`result = await app.call("build_skill", language="${lang}")`), guide.path)
    assert.ok(config.blocks.some(block => block.includes(`skill:\n  language: ${lang}`)), config.path)
    assert.ok(jobs.inline.has(`flowllm build_skill language=${lang}`), jobs.path)
  }
})

test('all four greeting examples use the page language', () => {
  for (const [lang, home] of [['en', ''], ['zh', 'zh/']]) {
    const readme = pages.get(home + 'readme/').blocks
    const html = read(home + 'readme/index.html')
    const greeting = lang === 'en' ? 'Hello, Flow!' : '你好，Flow！'
    assert.ok(html.includes(greeting))
    if (lang === 'en') assert.doesNotMatch(html, /你好|greet Flow in Chinese/)
    const start = readme.indexOf(`flowdemo greet name=Flow language=${lang}`)
    assert.ok(start >= 0)
    const examples = readme.slice(start, start + 4)
    assert.ok(examples[1].includes('FLOWLLM_URL'))
    assert.ok(examples[2].includes('FLOWLLM_URL') && examples[2].includes('FLOWLLM_TOKEN'))
    for (const code of examples.slice(1, 3)) assert.equal(code.match(/"language":\s*"(\w+)"/)?.[1], lang)
    assert.ok(examples[3].includes(`language="${lang}"`))
    assert.ok(examples[1].startsWith('curl --json') && examples[1].includes('/greet'))
    assert.ok(examples[2].includes('client.call_tool("greet"'))
    assert.ok(examples[3].includes('async with FlowDemo()') && examples[3].includes('app.call("greet"'))
    for (const path of [home + 'flowdemo/', 'docs/' + lang + '/getting-started/01-quickstart/']) {
      const { blocks } = pages.get(path)
      for (const code of examples) assert.ok(blocks.includes(code), path)
    }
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

test('each tab has its own sidebar, pagination and search index', () => {
  const all = [...pages.values()]
  for (const page of all) {
    const peers = all.filter(p => p.lang === page.lang)
    const home = page.tab === 'home'
    const targets = peers.filter(p => home ? p.tab !== 'home' : p.tab === page.tab)
    const paths = new Set(targets.map(p => p.path))
    const tabs = new Set(peers.map(p => p.tab))
    assert.equal(page.tabs.size, tabs.size, page.path)
    assert.deepEqual(new Set([...page.tabs].map(to => pages.get(to).tab)), tabs, page.path)
    if (!home) {
      assert.deepEqual(page.sidebar, paths, page.path)
      for (const path of page.pager) assert.ok(paths.has(path), `${page.path} links to another tab via pager`)
    }
    const file = `search/${page.lang}/${page.tab}.json`
    const results = JSON.parse(read(file)).map(entry => entry.url.split('#'))
    for (const [path, hash] of results) checkTarget(path, hash, file)
    assert.deepEqual(new Set(results.map(([path]) => path)), paths, file)
  }
})
