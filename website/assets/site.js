const root = document.documentElement
const translate = (en, zh) => root.lang === 'en' ? en : zh
const select = selector => document.querySelector(selector)
const all = selector => [...document.querySelectorAll(selector)]

const theme = select('.theme')
theme.setAttribute('aria-checked', String(root.dataset.theme === 'dark'))
theme.onclick = () => {
  root.dataset.theme = root.dataset.theme === 'dark' ? 'light' : 'dark'
  theme.setAttribute('aria-checked', String(root.dataset.theme === 'dark'))
  try { localStorage.setItem('theme', root.dataset.theme) } catch {}
}

const locale = select('.locale')
document.addEventListener('click', event => {
  if (!locale.contains(event.target)) locale.open = false
})
const drawer = select('#drawer')
const toggle = select('.menu-button')
function setMenu(open) {
  drawer.hidden = !open
  toggle.setAttribute('aria-expanded', String(open))
}
toggle.onclick = () => setMenu(drawer.hidden)
matchMedia('(max-width:960px)').onchange = () => setMenu(false)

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
let index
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
    if (!words.length && entry.section) continue
    const title = (entry.title + ' ' + entry.section).toLowerCase()
    const body = entry.text.toLowerCase()
    if (!words.every(word => title.includes(word) || body.includes(word))) continue
    const score = words.reduce((n, word) => n + (title.includes(word) ? 10 : 0) + (entry.section.toLowerCase() === word ? 15 : 0), 0)
    matches.push({ ...entry, score })
  }
  if (!matches.length) return message(translate('No results. Try another keyword.', '没有匹配结果，换个关键词试试。'))
  current = 0
  results.replaceChildren()
  for (const match of matches.sort((a, b) => b.score - a.score).slice(0, 24)) {
    const a = document.createElement('a')
    a.href = root.dataset.root + match.url
    a.textContent = [match.title, match.section].filter(Boolean).join(' › ')
    const excerpt = document.createElement('small')
    const start = Math.max(0, match.text.toLowerCase().indexOf(words[0]) - 30)
    excerpt.textContent = (start ? '…' : '') + match.text.slice(start, start + 115) + (match.text.length > start + 115 ? '…' : '')
    a.append(excerpt)
    a.onclick = () => dialog.close()
    results.append(a)
  }
  results.scrollTop = 0
  results.firstElementChild.classList.add('selected')
}

async function openSearch() {
  setMenu(false)
  locale.open = false
  if (!dialog.open) dialog.showModal()
  input.select()
  if (!index) {
    message(translate('Loading…', '加载中…'))
    try {
      const response = await fetch(`${root.dataset.root}search/${translate('en', 'zh')}/${root.dataset.tab}.json`)
      if (!response.ok) throw Error(response.status)
      index = await response.json()
    } catch {
      message(translate('Search unavailable. Please reopen to retry.', '搜索暂不可用，请重新打开重试。'))
      return
    }
  }
  search()
}
select('.search-btn').onclick = openSearch
input.oninput = search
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
    locale.open = false
  }
  if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === 'k') {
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
if (side) side.parentElement.scrollTop = side.offsetTop - side.parentElement.clientHeight / 2
