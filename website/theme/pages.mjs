import { icon, escape } from './ui.mjs'

function brand(site, root) {
  if (site.wordmark) return `<img class="wordmark" src="${root}${site.wordmark}" alt="${site.name}" width="120" height="30">`
  return `<img width="30" height="30" alt="" src="${root}${site.mark}">${site.name}`
}

function navigation(page, site, alternate, link) {
  const { t } = site
  const { root } = page
  const tabs = site.tabs.map(tab =>
    `<a href="${link(tab.groups[0].keys[0])}"${tab.id === page.tab ? ' aria-current="page"' : ''}>${tab.title}</a>`).join('')
  const search = t('Search docs', '搜索文档')
  const language = t('Switch to Simplified Chinese', '切换到英文')
  return `<a class="skip" href="#main">${t('Skip to content', '跳到正文')}</a>
    <header class="navbar"><div class="nav-inner">
      <a class="brand" href="${link('home')}" aria-label="${site.name} ${t('home', '首页')}">${brand(site, root)}</a>
      <button class="search-btn" type="button" aria-label="${search}" aria-haspopup="dialog">
        ${icon('search')}<span>${search}</span><kbd>⌘ K</kbd></button>
      <nav class="tabs" aria-label="${t('Documentation', '文档')}">${tabs}</nav>
      <div class="tools">
        <a class="locale" ${alternate} aria-label="${language}" title="${language}">${icon('language')}</a>
        <button class="theme" type="button" role="switch" aria-checked="false" aria-label="${t('Dark mode', '深色模式')}"><span>${icon('sun')}${icon('moon')}</span></button>
        <a class="repo" aria-label="GitHub" href="${site.repo}">${icon('github')}</a>
        <button class="menu-button" type="button" aria-label="${t('Menu', '目录')}" aria-expanded="false" aria-controls="drawer">
          ${icon('menu')}${icon('close')}</button>
      </div></div>
    </header>
    <div id="drawer" hidden>
      <nav aria-label="${t('Documentation', '文档')}">${tabs}<a href="${site.repo}">GitHub ${icon('external')}</a></nav>
      ${page.file ? sidebar(page, site, link) : ''}
    </div>
    <dialog aria-label="${search}">
      <form method="dialog">${icon('search')}<input aria-label="${search}" placeholder="${search}…" autocomplete="off" type="search" autofocus>
        <button aria-label="${t('Close', '关闭')}">Esc</button></form>
      ${page.file ? `<label class="scope"><input type="checkbox">${t('Only search ', '仅搜索')}${page.section}</label>` : ''}
      <div class="results" aria-live="polite"></div>
    </dialog>
    <div id="status" role="status"></div>`
}

function sidebar(page, site, link) {
  const { groups } = site.tabs.find(tab => tab.id === page.tab)
  return `<nav class="sidebar" aria-label="${page.section}">${groups.map(group => `
    <details open><summary>${group.title}${icon('next')}</summary>
    ${group.keys.map(key => `<a href="${link(key)}"${key === page.key ? ' aria-current="page"' : ''}>${escape(site.pages.get(key).label)}</a>`).join('')}
    </details>`).join('')}</nav>`
}

function reader(page, site, link, other) {
  const { t, title, file, toc } = page
  const peers = [...site.pages.values()].filter(p => p.tab === page.tab)
  const i = peers.indexOf(page)
  const adjacent = (p, label) => p ? `<a href="${link(p.key)}"><small>${label}</small>${escape(p.label)}</a>` : '<span></span>'
  const heading = page.key === 'readme' && site.logo
    ? `<img src="${page.root}${site.logo}" alt="${site.name}">` : escape(title)
  const source = `<a class="source" href="${site.repo}/blob/main/${file}">${t('View source', '查看源码')}${icon('external')}</a>`
  const implementation = page.implementation
    ? `<a class="implementation" href="${page.implementation.url}">${icon('steps')}${page.implementation.label}</a>`
    : ''
  const outline = t('On this page', '本页目录')
  const parallel = toc.length === other.toc.length && toc.every((h, i) => h.tag === other.toc[i].tag)
  const links = toc.map((h, i) => {
    if (!['h2','h3'].includes(h.tag)) return ''
    const translated = parallel ? other.toc[i] : other.toc.find(heading => heading.id === h.id)
    return `<a class="${h.tag}" href="#${h.id}" data-other="${translated?.id ?? ''}">${escape(h.title)}</a>`
  }).join('')
  return `<main id="main" class="docs">
    ${sidebar(page, site, link)}
    <article data-page="${page.key}">
      <div class="breadcrumb"><a href="${link(peers[0].key)}">${page.section}</a>${page.group === page.section ? '' : icon('next') + page.group}</div>
      <h1${page.titleId ? ` id="${page.titleId}"` : ''}>${heading}</h1>
      <details class="outline"><summary>${outline}</summary>${links}</details>
      ${page.article}
      <div class="sources">${source}${implementation}</div>
      <nav class="pager">${adjacent(peers[i - 1], t('Previous', '上一篇'))}${adjacent(peers[i + 1], t('Next', '下一篇'))}</nav>
    </article>
    <aside><strong>${outline}</strong>${links}${source}
      ${page.implementation ? `<a class="source related" href="${page.implementation.url}">${t('Implementation', '相关实现')}${icon('external')}</a>` : ''}
    </aside>
  </main>`
}

export function renderPage(page, site, other) {
  const { t, lang, pages } = site
  const { root, file } = page
  const alternate = `hreflang="${lang === 'zh' ? 'en' : 'zh'}" href="${root}${other.url || './'}"`
  function link(key) {
    const target = pages.get(key)
    if (!target) throw Error('Missing page ' + key)
    return root + (target.url || './')
  }
  const description = page.tagline || page.search?.[0].text.trim().slice(0, 175) || pages.get('readme')?.tagline || site.title(t)
  const title = file ? page.title + ' · ' + site.name : site.name + ' — ' + (site.title?.(t) ?? description.replace(/[.。]$/, ''))
  const extras = site.assets?.(page) ?? []
  return `<!doctype html>
<html lang="${lang === 'zh' ? 'zh-CN' : 'en'}" data-root="${root}" data-tab="${page.tab}" data-theme="light" data-theme-key="${site.themeKey}"${site.search ? ` data-search="${site.search}"` : ''}>
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>${escape(title)}</title>
  <meta name="author" content="${escape(site.author)}">
  <meta name="description" content="${escape(description)}">
  <meta name="keywords" content="${escape(site.keywords)}">
  <link rel="icon" type="image/svg+xml" href="${root}${site.mark}">
  <link rel="alternate" ${alternate}>
  <link rel="preload" href="${root}assets/geist.woff2" as="font" type="font/woff2" crossorigin>
  <script>try { if (localStorage.getItem(document.documentElement.dataset.themeKey) === 'dark') document.documentElement.dataset.theme = 'dark' } catch {}</script>
  <link rel="stylesheet" href="${root}assets/base.css">
  <link rel="stylesheet" href="${root}assets/${file ? 'docs' : 'home'}.css">
  ${file ? '' : `<link rel="stylesheet" href="${root}assets/landing.css">`}
  ${extras.map(asset => asset.endsWith('.css') ? `<link rel="stylesheet" href="${root}assets/${asset}">`
    : `<script type="module" src="${root}assets/${asset}"></script>`).join('\n  ')}
  <script type="module" src="${root}assets/site.js"></script>
  ${file || site.landingScript === false ? '' : `<script type="module" src="${root}assets/landing.js"></script>`}
</head>
<body>
  ${navigation(page, site, alternate, link)}
  ${file ? reader(page, site, link, other) : site.landing(page, site, link)}
  <footer><div><a class="brand" href="${link('home')}">${brand(site, root)}</a>
    <span>${escape(site.author)} · <a href="${site.repo}/blob/main/LICENSE">Apache 2.0</a></span>
    ${site.footer(t).map(([key, label]) => `<a href="${link(key)}">${label}</a>`).join('')}
    <a href="${site.repo}">GitHub ${icon('external')}</a>
  </div></footer>
</body></html>\n`
}
