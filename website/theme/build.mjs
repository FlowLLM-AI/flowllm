import { cpSync, existsSync, mkdirSync, readFileSync, readdirSync, rmSync, statSync, writeFileSync } from 'node:fs'
import { dirname, join, normalize } from 'node:path/posix'
import { fileURLToPath } from 'node:url'
import { parse as parseToml } from 'smol-toml'
import { parse } from './markdown.mjs'
import { renderPage } from './pages.mjs'

function article(content, file, key, pairedLinks) {
  if (key === 'readme') {
    // Keep the leading project note and tagline, but skip the logo and badges.
    const note = content.match(/^> .+/)?.[0]
    const tagline = content.match(/<strong>([^<]+)<\/strong>/)?.[1].trim()
    if (!tagline) throw Error('Missing tagline in ' + file)
    const body = content.slice(content.indexOf('## ')).replace(/<img src="([^"]+)"[^>]+alt="([^"]+)">/g, '![$2]($1)')
    return { title: 'README', tagline, body: [tagline, note, body].filter(Boolean).join('\n\n') }
  }
  if (!pairedLinks) {
    const match = content.match(/^# (.+)\n+/)
    if (!match) throw Error('Missing title in ' + file)
    return { title: match[1], body: content.slice(match[0].length) }
  }
  const match = content.match(/^# (.+)\n\s*\[(?:中文|简体中文|English)\]\(([^)]+)\)\s*\n/)
  if (!match) throw Error('Check title and language link in ' + file)
  return { title: match[1], translation: join(dirname(file), match[2]), body: content.slice(match[0].length) }
}

function destination({ repo, homepage, root, sources, published }, page, url) {
  const path = url.split(/[?#]/, 1)[0]
  const suffix = url.slice(path.length)
  const anchor = suffix.split('#')[1]
  function pageLink(target) {
    // Landing page IDs come from the HTML template and are checked in the rendered site tests.
    if (anchor && target.file) page.anchors.push({ target, anchor })
    return page.root + (target.url || './') + suffix
  }
  if (path.startsWith(homepage)) {
    const target = published.get(path)
    if (!target) throw Error(`${page.file} links to missing ${path}`)
    return pageLink(target)
  }
  const sourcesOnGitHub = [repo + '/blob/main/', repo + '/tree/main/', repo.replace('github.com', 'raw.githubusercontent.com') + '/main/']
  const prefix = sourcesOnGitHub.find(value => path.toLowerCase().startsWith(value.toLowerCase()))
  const local = prefix ? path.slice(prefix.length) : path
  if (/^(?:\w+:|\/\/)/.test(local)) return url
  const file = path ? normalize(local === path ? join(dirname(page.file), local) : local) : page.file
  const target = sources.get(file)
  if (target) return pageLink(target)
  if (file.startsWith('..') || !existsSync(join(root, file))) throw Error(`${page.file} links to missing ${file}`)
  if (file.startsWith('docs/figure/') || file.startsWith('docs/data/')) return page.root + file.slice(5) + suffix
  return `${repo}/${statSync(join(root, file)).isDirectory() ? 'tree' : 'blob'}/main/${file}${suffix}`
}

function assets(root, out) {
  rmSync(out, { recursive: true, force: true })
  cpSync(new URL('./assets/', import.meta.url), out + '/assets', { recursive: true })
  const local = join(root, 'website/assets')
  if (existsSync(local)) cpSync(local, out + '/assets', { recursive: true, force: false, errorOnExist: true })
  for (const font of ['geist', 'space-grotesk', 'jetbrains-mono']) {
    const variable = font !== 'jetbrains-mono'
    const dir = dirname(fileURLToPath(import.meta.resolve(`@fontsource${variable ? '-variable' : ''}/${font}/package.json`)))
    cpSync(`${dir}/files/${font}-latin-${variable ? 'wght' : '400'}-normal.woff2`, `${out}/assets/${font}.woff2`)
    cpSync(dir + '/LICENSE', `${out}/assets/${font}-LICENSE.txt`)
  }
}

export function buildSite(rootURL, config) {
  const root = fileURLToPath(rootURL)
  const out = join(root, 'website/dist')
  const read = file => readFileSync(join(root, file), 'utf8')
  function write(file, source) {
    mkdirSync(dirname(join(out, file)), { recursive: true })
    writeFileSync(join(out, file), source)
  }
  function copy(file, target) {
    cpSync(join(root, file), join(out, target), { recursive: true })
  }
  const { project } = parseToml(read('pyproject.toml'))
  const { repo, homepage = project.urls?.Homepage } = config
  if (!homepage?.endsWith('/')) throw Error('Set homepage to the public site URL with a trailing slash')
  const author = project.authors?.map(person => person.name).join(', ') ?? config.name
  const keywords = project.keywords?.join(', ') ?? config.name
  const python = project['requires-python'].replace(/^>=(\d+(?:\.\d+)*)$/, '$1+')
  assets(root, out)
  const common = config.prepare?.({ copy, read, write })
  const routes = new Set()
  const sources = new Map()
  const sites = new Map()
  for (const lang of ['en', 'zh']) {
    const t = (en, zh) => lang === 'en' ? en : zh
    const prefix = config.prefix?.(lang) ?? t('', 'zh/')
    const folder = `docs/${lang}/`
    const { tabs, labels = {} } = config.navigation(t, lang)
    const data = { lang, t, repo, python, ...common, ...config.data?.(t, lang) }
    const home = { ...data, key: 'home', tab: 'home', url: prefix }
    const pages = new Map([['home', home]])
    for (const tab of tabs) {
      for (const group of tab.groups) {
        for (const key of group.keys) {
          const { file, url } = config.route({ key, tab: tab.id, folder, prefix, lang, t })
          if (sources.has(file) || pages.has(key)) throw Error('Duplicate navigation entry for ' + file)
          const doc = article(read(file), file, key, config.pairedLinks !== false)
          const page = { ...data, ...doc, key, file, url, label: labels[key] ?? doc.title,
            tab: tab.id, section: tab.title, group: group.title }
          const owner = config.implementation?.(page)
          if (typeof owner === 'string') {
            if (!existsSync(join(root, owner))) throw Error('Missing implementation ' + owner)
            page.implementation = { label: owner, url: repo + '/blob/main/' + owner }
          } else page.implementation = owner
          pages.set(key, page)
          sources.set(file, page)
        }
      }
    }
    for (const entry of readdirSync(join(root, folder), { recursive: true })) {
      const file = entry.replaceAll('\\', '/')
      if (file.endsWith('.md') && !sources.has(folder + file)) throw Error('Missing navigation for ' + file)
    }
    sites.set(lang, { mark: 'assets/mark.svg', ...config, lang, t, tabs, pages, home, author, keywords, ...common })
  }
  const pages = [...sites.values()].flatMap(site => [...site.pages.values()])
  const published = new Map()
  for (const page of pages) {
    const { url } = page
    if (url.startsWith('/') || url.includes('\\') || url.split('/').some(part => part === '..' || part === '.')) {
      throw Error('Invalid route ' + url)
    }
    page.output = !url || url.endsWith('/') ? url + 'index.html' : url + '.html'
    if (routes.has(page.output)) throw Error('Duplicate output ' + page.output)
    routes.add(page.output)
    published.set(homepage + url, page)
  }
  if (config.rootHome && routes.has('index.html')) throw Error('Duplicate root homepage')
  const context = { root, repo, homepage, published, sources }
  for (const page of pages) {
    page.root = '../'.repeat(page.url.split('/').length - 1)
    if (page.file) parse(page, config, (from, url) => destination(context, from, url))
  }
  config.finalize?.(pages, write)
  for (const site of sites.values()) {
    const { lang, pages } = site
    config.beforeRender?.(site)
    const other = sites.get(lang === 'en' ? 'zh' : 'en')
    const index = []
    for (const page of pages.values()) {
      const translated = other.pages.get(page.key)
      if (!translated || translated.tab !== page.tab || (page.translation && page.translation !== translated.file)) {
        throw Error('Check translation for ' + page.file)
      }
      for (const { target, anchor } of page.anchors ?? []) {
        const id = decodeURIComponent(anchor)
        if (target.titleId !== id && !target.toc.some(h => h.id === id)) throw Error(`Missing ${target.file}#${anchor}`)
      }
      for (const entry of page.search ?? []) index.push({ ...entry, tab: page.tab, category: page.section })
      write(page.output, renderPage(page, site, translated))
    }
    if (config.rootHome === lang) {
      const home = { ...site.home, url: '', root: '' }
      write('index.html', renderPage(home, site, other.home))
    }
    write(`search/${lang}.json`, JSON.stringify(index))
  }
  const count = readdirSync(out, { recursive: true }).filter(file => file.endsWith('.html')).length
  console.log(`Built ${count} HTML files in website/dist`)
}
