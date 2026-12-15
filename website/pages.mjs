import { icon, escape, repo } from './ui.mjs'
import { landing } from './landing.mjs'

function navigation(page, peers, other, link) {
  const { t, root } = page
  const tabs = peers.filter((p, i) => p.tab !== peers[i - 1]?.tab).map(p =>
    `<a href="${link(p.key)}" ${p.tab === page.tab ? 'aria-current="page"' : ''}>${p.group}</a>`).join('')
  const search = t('Search docs', '搜索文档')
  const scope = page.file ? t('Search ' + page.group, '搜索' + page.group) : search
  const translation = root + (other.url || './')
  return `<a class="skip" href="#main">${t('Skip to content', '跳到正文')}</a>
    <header class="navbar"><div class="nav-inner">
      <a class="brand" href="${link('home')}"><img width="31" height="29" alt="" src="${root}assets/mark.svg">FlowLLM</a>
      <button class="search-btn" type="button" aria-label="${scope}" aria-haspopup="dialog">
        ${icon('search')}<span>${search}</span><kbd>⌘ K</kbd></button>
      <nav class="tabs">${tabs}</nav>
      <div class="tools">
        <details class="locale">
          <summary aria-label="${t('Language', '语言')}">${icon('language')}${icon('next')}</summary>
          <div><a lang="en" hreflang="en" href="${t(link(page.key), translation)}">English ${t(icon('check'), '')}</a>
            <a lang="zh-CN" hreflang="zh" href="${t(translation, link(page.key))}">简体中文 ${t('', icon('check'))}</a></div>
        </details>
        <button class="theme" type="button" role="switch" aria-checked="false" aria-label="${t('Dark mode', '深色模式')}"><span>${icon('sun')}${icon('moon')}</span></button>
        <a class="repo" aria-label="GitHub" href="${repo}">${icon('github')}</a>
        <button class="menu-button" type="button" aria-label="${t('Menu', '目录')}" aria-expanded="false" aria-controls="drawer">
          ${icon('menu')}${icon('close')}</button>
      </div></div>
    </header>
    <div id="drawer" hidden>
      <nav>${tabs}<a href="${repo}">GitHub ${icon('external')}</a></nav>
      ${page.file ? sidebar(page, peers.filter(p => p.tab === page.tab)) : ''}
    </div>
    <dialog aria-label="${scope}">
      <form method="dialog">${icon('search')}<input aria-label="${scope}" placeholder="${scope}…" autocomplete="off" type="search" autofocus>
        <button aria-label="${t('Close', '关闭')}">Esc</button></form>
      <div class="results" aria-live="polite"></div>
    </dialog>
    <div id="status" role="status"></div>`
}

function sidebar(page, peers) {
  return `<nav class="sidebar" aria-label="${page.group}"><strong>${page.group}</strong>${peers.map(p => {
    const label = p.key === 'index.md' ? page.t('Documentation index', '文档总览') : p.title
    return `<a href="${page.root}${p.url}" ${p === page ? 'aria-current="page"' : ''}>${escape(label)}</a>`
  }).join('')}</nav>`
}

function reader(page, peers) {
  const { t, root, title, file, toc } = page
  const i = peers.indexOf(page)
  const adjacent = (p, label) => p?.file ? `<a href="${root}${p.url}"><small>${label}</small>${escape(p.title)}</a>` : '<span></span>'
  const source = `<a class="source" href="${repo}/blob/main/${file}">${t('View source', '查看源码')}${icon('external')}</a>`
  return `<main id="main" class="docs">
    ${sidebar(page, peers)}
    <article><div class="eyebrow">${page.group}</div><h1>${escape(title)}</h1>
      ${page.article}${source}
      <nav class="pager">${adjacent(peers[i - 1], t('Previous', '上一篇'))}${adjacent(peers[i + 1], t('Next', '下一篇'))}</nav>
    </article>
    <aside><strong>${t('On this page', '本页目录')}</strong>
      ${toc.filter(h => h.tag === 'h2').map(h => `<a href="#${h.id}">${escape(h.title)}</a>`).join('')}
      ${source}</aside>
  </main>`
}

export function renderPage(page, peers, other) {
  const { t, root, lang, file } = page
  function link(key) {
    const target = peers.find(p => p.key === key)
    if (!target) throw Error('Missing page ' + key)
    return root + (target.url || './')
  }
  const title = file ? escape(page.title) + ' · FlowLLM' : 'FlowLLM — ' + t('Build agent-ready Python applications', '面向 AI Agent 的 Python 应用开发框架')
  const description = page.search?.[0].text.trim().slice(0, 175) || peers.find(p => p.key === 'readme').tagline
  return `<!doctype html>
<html lang="${lang === 'zh' ? 'zh-CN' : 'en'}" data-root="${root}" data-tab="${page.tab}" data-theme="light">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>${title}</title>
  <meta name="author" content="${escape(page.author)}">
  <meta name="description" content="${escape(description)}">
  <meta name="keywords" content="${escape(page.keywords)}">
  <link rel="icon" type="image/svg+xml" href="${root}assets/mark.svg">
  <link rel="alternate" hreflang="${other.lang}" href="${root}${other.url || './'}">
  <link rel="preload" href="${root}assets/geist.woff2" as="font" type="font/woff2" crossorigin>
  <script>try { if (localStorage.getItem('theme') === 'dark') document.documentElement.dataset.theme = 'dark' } catch {}</script>
  <link rel="stylesheet" href="${root}assets/base.css">
  <link rel="stylesheet" href="${root}assets/${file ? 'docs' : 'landing'}.css">
  <script defer src="${root}assets/site.js"></script>
  ${file ? '' : `<script defer src="${root}assets/landing.js"></script>`}
</head>
<body>
  ${navigation(page, peers, other, link)}
  ${file ? reader(page, peers.filter(p => p.tab === page.tab)) : landing(page, peers, link)}
  <footer><div><a class="brand" href="${link('home')}"><img src="${root}assets/mark.svg" width="27" height="26" alt="">FlowLLM</a>
    <span>${escape(page.author)} · <a href="${repo}/blob/main/LICENSE">Apache 2.0</a></span>
    <a href="${link('index.md')}">${t('Docs', '文档')}</a><a href="${link('flowdemo')}">FlowDemo</a><a href="${link('readme')}">README</a>
    <a href="${link('contributing.md')}">${t('Contributing', '参与贡献')}</a><a href="${repo}">GitHub ${icon('external')}</a>
  </div></footer>
</body></html>\n`
}
