const root = document.documentElement
export const translate = (en, zh) => root.lang === 'en' ? en : zh
export const select = selector => document.querySelector(selector)
export const all = selector => [...document.querySelectorAll(selector)]

const theme = select('.theme')
theme.setAttribute('aria-checked', String(root.dataset.theme === 'dark'))
theme.onclick = () => {
  root.dataset.theme = root.dataset.theme === 'dark' ? 'light' : 'dark'
  theme.setAttribute('aria-checked', String(root.dataset.theme === 'dark'))
  try { localStorage.setItem(root.dataset.themeKey, root.dataset.theme) } catch {}
}

const drawer = select('#drawer')
const toggle = select('.menu-button')
function setMenu(open) {
  if (!open && !drawer.hidden) toggle.focus()
  drawer.hidden = !open
  select('main').inert = open
  select('footer').inert = open
  toggle.setAttribute('aria-expanded', String(open))
}
toggle.onclick = () => setMenu(drawer.hidden)
matchMedia('(width < 960px)').onchange = () => setMenu(false)

// Share collapsed groups between the drawer and desktop within the active tab.
const groups = all('main .sidebar details')
const mobileGroups = all('#drawer .sidebar details')
groups.forEach((group, i) => {
  const pair = [group, mobileGroups[i]]
  const key = root.dataset.themeKey + ':sidebar:' + root.dataset.tab + ':' + i
  let closed = false
  try { closed = sessionStorage.getItem(key) === 'closed' } catch {}
  const showCurrent = !!group.querySelector('[aria-current]')
  for (const item of pair) {
    item.open = !closed || showCurrent
    item.ontoggle = () => {
      for (const other of pair) other.open = item.open
      try { sessionStorage.setItem(key, item.open ? 'open' : 'closed') } catch {}
    }
  }
})

let timer
for (const button of all('.copy-code')) {
  button.onclick = async () => {
    const source = button.closest('.code-block').querySelector('code')
    const status = select('#status')
    try {
      await navigator.clipboard.writeText(source.textContent)
      button.classList.add('done')
      setTimeout(() => button.classList.remove('done'), 1800)
      status.textContent = translate('Copied', '已复制')
    } catch {
      getSelection().selectAllChildren(source)
      status.textContent = translate('Press Ctrl/Cmd + C to copy', '按 Ctrl / ⌘ + C 复制')
    }
    clearTimeout(timer)
    timer = setTimeout(() => { status.textContent = '' }, 1800)
  }
}

const dialog = select('dialog')
const input = dialog.querySelector('input')
const results = select('.results')
const scope = select('.scope input')
let index, extraResults
let current = 0
function message(text) {
  const paragraph = document.createElement('p')
  paragraph.textContent = text
  results.replaceChildren(paragraph)
}
function search() {
  if (!index) return
  const words = input.value.trim().toLowerCase().split(/\s+/).filter(Boolean)
  const matches = []
  for (const entry of index) {
    if (scope?.checked && entry.tab !== root.dataset.tab) continue
    if (!words.length && entry.section) continue
    const title = (entry.title + ' ' + entry.section).toLowerCase()
    const body = entry.text.toLowerCase()
    if (!words.every(word => title.includes(word) || body.includes(word))) continue
    const score = words.reduce((n, word) => n + (title.includes(word) ? 10 : 0) + (entry.section.toLowerCase() === word ? 15 : 0), 0)
    matches.push({ ...entry, score: score + (entry.tab === root.dataset.tab ? 1 : 0) })
  }
  const extra = words.length && !scope?.checked ? extraResults?.(input.value) ?? [] : []
  if (!matches.length && !extra.length) return message(translate('No results. Try another keyword.', '没有匹配结果，换个关键词试试。'))
  current = 0
  results.replaceChildren()
  if (extra.length) section(translate('Data', '数据'), extra)
  section(extra.length ? translate('Docs', '文档') : '', matches.sort((a, b) => b.score - a.score).slice(0, 24))
  function section(label, items) {
    if (!items.length) return
    if (label) {
      const heading = document.createElement('div')
      heading.className = 'eyebrow'
      heading.textContent = label
      results.append(heading)
    }
    for (const item of items) addResult(item)
  }
  function addResult(match) {
    const a = document.createElement('a')
    a.href = root.dataset.root + match.url
    a.textContent = [match.category, match.title, match.section].filter(Boolean).join(' › ')
    const excerpt = document.createElement('small')
    const start = Math.max(0, match.text.toLowerCase().indexOf(words[0]) - 30)
    excerpt.textContent = (start ? '…' : '') + match.text.slice(start, start + 115) + (match.text.length > start + 115 ? '…' : '')
    a.append(excerpt)
    a.onclick = () => {
      dialog.close()
      if (a.href === location.href) syncSection()
    }
    results.append(a)
  }
  results.scrollTop = 0
  results.querySelector('a').classList.add('selected')
}

async function openSearch() {
  setMenu(false)
  if (!dialog.open) dialog.showModal()
  input.select()
  if (!index) {
    message(translate('Loading…', '加载中…'))
    try {
      const lang = translate('en', 'zh')
      async function json(path) {
        const response = await fetch(root.dataset.root + path)
        if (!response.ok) throw Error(response.status)
        return response.json()
      }
      const extension = root.dataset.search
      const extra = extension && import('./' + extension).then(module => module.load(lang, json))
      const loaded = await Promise.all([json(`search/${lang}.json`), extra])
      index = loaded[0]
      extraResults = loaded[1]
    } catch {
      message(translate('Search unavailable. Please reopen to retry.', '搜索暂不可用，请重新打开重试。'))
      return
    }
  }
  search()
}
select('.search-btn').onclick = openSearch
input.oninput = search
if (scope) scope.onchange = search
dialog.onclick = event => { if (event.target === dialog) dialog.close() }
input.onkeydown = event => {
  if (event.isComposing || !['ArrowUp', 'ArrowDown', 'Enter'].includes(event.key)) return
  event.preventDefault()
  const links = results.querySelectorAll('a')
  if (!links.length) return
  if (event.key === 'Enter') return links[current].click()
  links[current].classList.remove('selected')
  current = (current + (event.key === 'ArrowUp' ? -1 : 1) + links.length) % links.length
  links[current].classList.add('selected')
  links[current].scrollIntoView({ block:'nearest' })
}
if (!/Mac|iPhone|iPad/.test(navigator.platform)) select('kbd').textContent = 'Ctrl K'
document.addEventListener('keydown', event => {
  if (event.key === 'Escape' && !event.isComposing) {
    if (dialog.open) {
      event.preventDefault()
      dialog.close()
    }
    setMenu(false)
  }
  if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === 'k') {
    select('.viewer[open]')?.close()
    event.preventDefault()
    openSearch()
  }
})

const toc = all('aside a[href^="#"]')
if (toc.length) {
  const heads = toc.map(a => document.getElementById(decodeURIComponent(a.hash.slice(1))))
  let active
  function highlight() {
    let next = heads.findLastIndex(h => h.getBoundingClientRect().top < 135)
    if (innerHeight + scrollY >= root.scrollHeight - 2) next = heads.length - 1
    if (next === active) return
    toc[active]?.removeAttribute('aria-current')
    toc[next]?.setAttribute('aria-current', 'location')
    active = next
  }
  window.addEventListener('scroll', highlight, { passive:true })
  highlight()
}
const side = select('main .sidebar a[aria-current]')
if (side) {
  const sidebar = side.closest('.sidebar')
  if (side.offsetTop + side.offsetHeight > sidebar.clientHeight) {
    sidebar.scrollTop = side.offsetTop - sidebar.clientHeight / 2
  }
}

// Keep long parameter tables readable on narrow screens.
for (const table of all('article table')) {
  const headings = table.tHead?.rows[0].cells
  if (!headings || headings.length < 3) continue
  for (const row of table.tBodies[0]?.rows ?? []) {
    for (const cell of row.cells) cell.dataset.label = headings[cell.cellIndex].textContent
  }
  table.classList.add('stackable')
}

const outline = select('.outline')
if (outline) {
  outline.addEventListener('click', event => {
    if (event.target.closest('a')) outline.open = false
  })
}
const locale = select('.locale')
function syncSection() {
  const id = location.hash
  let fragment = id.slice(1)
  try { fragment = decodeURIComponent(fragment) } catch {}
  const target = document.getElementById(fragment)
  if (target?.matches('article details[id^="example-"]')) {
    // A search hit can be inside more than one collapsed example.
    for (let box = target; box; box = box.parentElement.closest('details')) box.open = true
    target.scrollIntoView({ block: 'start' })
  }
  const heading = toc.find(a => a.getAttribute('href') === '#' + fragment)
  locale.hash = heading ? heading.dataset.other : id
}
window.addEventListener('hashchange', syncSection)
syncSection()

// Keep diagrams in the reading context, including when viewed on a narrow screen.
for (const image of all('article p img, [data-diagram]')) {
  if (image.closest('a')) continue
  const open = document.createElement('button')
  open.type = 'button'
  open.className = 'diagram'
  open.title = translate('Expand diagram', '放大图示')
  open.setAttribute('aria-label', open.title + ' · ' + image.alt)
  open.setAttribute('aria-haspopup', 'dialog')
  image.replaceWith(open)
  open.append(image)
  open.onclick = () => {
    const viewer = document.createElement('dialog')
    viewer.className = 'viewer'
    viewer.setAttribute('aria-label', image.alt)
    const controls = document.createElement('div')
    controls.className = 'controls'
    const canvas = document.createElement('div')
    canvas.className = 'canvas'
    canvas.tabIndex = 0
    canvas.append(image.cloneNode())
    const zoom = document.createElement('button')
    const close = document.createElement('button')
    const setZoom = expanded => {
      canvas.classList.toggle('expanded', expanded)
      zoom.textContent = expanded ? translate('Fit to screen', '适应屏幕') : translate('Zoom in', '放大')
    }
    setZoom(false)
    zoom.onclick = () => setZoom(!canvas.classList.contains('expanded'))
    close.textContent = translate('Close', '关闭')
    close.onclick = () => viewer.close()
    viewer.onclick = event => { if (event.target === viewer) viewer.close() }
    viewer.onclose = () => viewer.remove()
    controls.append(zoom, close)
    viewer.append(controls, canvas)
    document.body.append(viewer)
    viewer.showModal()
  }
}

// The landing page supplies the content and any additional behavior for a selection.
export function choose(group, value) {
  for (const button of all(`[data-set="${group}"]`)) {
    button.setAttribute('aria-pressed', String(button.value === value))
  }
  for (const panel of all(`[data-show="${group}"]`)) panel.hidden = panel.dataset.value !== value
  document.dispatchEvent(new CustomEvent('docs:choose', { detail: { group, value } }))
}
for (const button of all('[data-set]')) button.onclick = () => choose(button.dataset.set, button.value)

const motion = select('.motion')
if (motion) motion.onclick = () => {
  const paused = select('.visual').classList.toggle('paused')
  motion.setAttribute('aria-label', paused ? translate('Play animation', '播放动画') : translate('Pause animation', '暂停动画'))
}
