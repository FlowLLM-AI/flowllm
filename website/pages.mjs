import { icon, escape, repo } from './ui.mjs'
import { landing } from './landing.mjs'

function navigation(page, site, alternate, link) {
  const { t } = site
  const { root } = page
  const tabs = site.tabs.map(tab =>
    `<a href="${link(tab.groups[0].keys[0])}"${tab.id === page.tab ? ' aria-current="page"' : ''}>${tab.title}</a>`).join('')
  const search = t('Search docs', '搜索文档')
  const language = t('Switch to Simplified Chinese', '切换到英文')
  return `<a class="skip" href="#main">${t('Skip to content', '跳到正文')}</a>
    <header class="navbar"><div class="nav-inner">
      <a class="brand" href="${link('home')}" aria-label="FlowLLM ${t('home', '首页')}"><img width="31" height="29" alt="" src="${root}assets/mark.svg">FlowLLM</a>
      <button class="search-btn" type="button" aria-label="${search}" aria-haspopup="dialog">
        ${icon('search')}<span>${search}</span><kbd>⌘ K</kbd></button>
      <nav class="tabs" aria-label="${t('Documentation', '文档')}">${tabs}</nav>
      <div class="tools">
        <a class="locale" ${alternate} aria-label="${language}" title="${language}">${icon('language')}</a>
        <button class="theme" type="button" role="switch" aria-checked="false" aria-label="${t('Dark mode', '深色模式')}"><span>${icon('sun')}${icon('moon')}</span></button>
        <a class="repo" aria-label="GitHub" href="${repo}">${icon('github')}</a>
        <button class="menu-button" type="button" aria-label="${t('Menu', '目录')}" aria-expanded="false" aria-controls="drawer">
          ${icon('menu')}${icon('close')}</button>
      </div></div>
    </header>
    <div id="drawer" hidden>
      <nav aria-label="${t('Documentation', '文档')}">${tabs}<a href="${repo}">GitHub ${icon('external')}</a></nav>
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
  const source = `<a class="source" href="${repo}/blob/main/${file}">${t('View source', '查看源码')}${icon('external')}</a>`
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
    <article>
      <div class="breadcrumb"><a href="${link(peers[0].key)}">${page.section}</a>${icon('next')}${page.group}</div>
      <h1>${escape(title)}</h1>
      <details class="outline"><summary>${outline}</summary>${links}</details>
      ${page.article}
      <div class="sources">${source}${implementation}</div>
      <nav class="pager">${adjacent(peers[i - 1], t('Previous', '上一篇'))}${adjacent(peers[i + 1], t('Next', '下一篇'))}</nav>
    </article>
    <aside><strong>${outline}</strong>${links}${source}</aside>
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
  const title = file ? escape(page.title) + ' · FlowLLM' : 'FlowLLM — ' + t('Reference app and developer guide for reme.app', 'reme.app 参考应用与开发手册')
  const description = page.search?.[0].text.trim().slice(0, 175) || pages.get('readme').tagline
  return `<!doctype html>
<html lang="${lang === 'zh' ? 'zh-CN' : 'en'}" data-root="${root}" data-tab="${page.tab}" data-theme="light">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>${title}</title>
  <meta name="author" content="${escape(site.author)}">
  <meta name="description" content="${escape(description)}">
  <meta name="keywords" content="${escape(site.keywords)}">
  <link rel="icon" type="image/svg+xml" href="${root}assets/mark.svg">
  <link rel="alternate" ${alternate}>
  <link rel="preload" href="${root}assets/geist.woff2" as="font" type="font/woff2" crossorigin>
  <script>try { if (localStorage.getItem('flowllm-theme') === 'dark') document.documentElement.dataset.theme = 'dark' } catch {}</script>
  <link rel="stylesheet" href="${root}assets/base.css">
  <link rel="stylesheet" href="${root}assets/${file ? 'docs' : 'landing'}.css">
  <script defer src="${root}assets/site.js"></script>
  ${file ? '' : `<script defer src="${root}assets/landing.js"></script>`}
</head>
<body>
  ${navigation(page, site, alternate, link)}
  ${file ? reader(page, site, link, other) : landing(page, site, link)}
  <footer><div><a class="brand" href="${link('home')}"><img src="${root}assets/mark.svg" width="27" height="26" alt="">FlowLLM</a>
    <span>${escape(site.author)} · <a href="${repo}/blob/main/LICENSE">Apache 2.0</a></span>
    <a href="${link('overview')}">${t('Docs', '文档')}</a><a href="${link('flowdemo')}">FlowDemo</a><a href="${link('readme')}">README</a>
    <a href="${link('contributing')}">${t('Contributing', '参与贡献')}</a><a href="${repo}">GitHub ${icon('external')}</a>
  </div></footer>
</body></html>\n`
}
