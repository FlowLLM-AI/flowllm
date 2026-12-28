import hljs from 'highlight.js/lib/common'

const icons = {
  clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
  reset: '<path d="M3 10a9 9 0 1 1 2 8M3 4v6h6"/>',
  timeline: '<path d="M3 5h7m5 0h6M6 12h11M3 19h4m5 0h8" stroke-width="3"/>',
  list: '<path d="M8 5h13M8 12h13M8 19h13M3 5h.2M3 12h.2M3 19h.2"/>',
  download: '<path d="M12 3v12m-5-5 5 5 5-5M4 16v4h16v-4"/>',
  sliders: '<path d="M3 7h4m4 0h10M3 17h10m4 0h4"/><circle cx="9" cy="7" r="2"/><circle cx="15" cy="17" r="2"/>',
  pause: '<path d="M8 5v14m8-14v14" stroke-width="3"/>',
  play: '<path d="m7 5 12 7-12 7Z" fill="currentColor"/>',
  steps: '<rect x="3" y="3" width="7" height="7" rx="2"/><rect x="14" y="14" width="7" height="7" rx="2"/><path d="M6 10v5q0 3 3 3h5m-3-3 3 3-3 3"/>',
  arrow: '<path d="M4 12h16m-7-7 7 7-7 7"/>',
  external: '<path d="M5 19 19 5M5 5h14v14"/>',
  next: '<path d="m9 6 6 6-6 6"/>',
  menu: '<path d="M3 6h18M3 12h18M3 18h18"/>',
  close: '<path d="m5 5 14 14M19 5 5 19"/>',
  search: '<circle cx="10.5" cy="10.5" r="7"/><path d="m16 16 5 5"/>',
  sun: '<circle cx="12" cy="12" r="4.5"/><path d="M12 1v2m0 18v2M1 12h2m18 0h2M4 4l1.5 1.5m13 13L20 20M4 20l1.5-1.5m13-13L20 4"/>',
  moon: '<path d="M20.8 13A9 9 0 0 1 11 3.2 9 9 0 1 0 20.8 13Z"/>',
  language: '<path d="M2 5h12M8 2v3M5 8q1.5 5 7 7m0-10Q10 15 2 17M12 22l5-13 5 13m-8.5-4h7"/>',
  copy: '<rect x="8" y="8" width="13" height="13" rx="2"/><path d="M16 5a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2"/>',
  check: '<path d="m4 12 5 5L20 6"/>',
  github: '<path fill="currentColor" stroke="none" d="M12 .5a11.8 11.8 0 0 0-3.73 23c.6.1.81-.26.81-.58v-2.25c-3.3.7-4-1.4-4-1.4-.52-1.37-1.3-1.73-1.3-1.73-1.06-.72.08-.72.08-.72 1.18.08 1.8 1.22 1.8 1.22 1.06 1.8 2.78 1.27 3.45.97.1-.77.42-1.28.75-1.58-2.64-.3-5.4-1.32-5.4-5.84 0-1.3.45-2.35 1.21-3.17-.12-.3-.52-1.5.12-3.12 0 0 .99-.32 3.26 1.21a11.2 11.2 0 0 1 5.92 0c2.27-1.53 3.26-1.21 3.26-1.21.64 1.62.24 2.82.12 3.12.76.82 1.21 1.87 1.21 3.17 0 4.54-2.77 5.54-5.42 5.83.43.37.81 1.1.81 2.2v3.3c0 .33.22.7.82.58A11.8 11.8 0 0 0 12 .5Z"/>',
  cli: '<rect x="2" y="4" width="20" height="16" rx="3"/><path d="m6.5 9 3 3-3 3m6 0h4"/>',
  mcp: '<path d="m3 13 9-9a3.18 3.18 0 0 1 4.5 4.5L9 16m-3-1 7-7a3.18 3.18 0 0 1 4.5 4.5L11 19l3 3m2-14 1-1a3.18 3.18 0 0 1 4.5 4.5L15 18"/>',
  http: '<circle cx="12" cy="12" r="9.5"/><ellipse cx="12" cy="12" rx="4" ry="9.5"/><path d="M2.5 12h19"/>',
  sdk: '<path d="M12 2c-4 0-5 1-5 3v2h6v1H5q-3 0-3 4t3 4h1v-1q0-4 4-4h4q3 0 3-3V5c0-2-1-3-5-3Zm0 20c4 0 5-1 5-3v-2h-6v-1h8q3 0 3-4t-3-4h-1v1q0 4-4 4h-4q-3 0-3 3v3c0 2 1 3 5 3ZM10 4h.1M14 19.5h.1" stroke-width="1.5"/>',
  file: '<path d="M5 2h10l5 5v15H5zM14 2v6h6M9 12h7M9 16h4"/>',
}

export function icon(name) {
  return `<svg class="icon ${name}" aria-hidden="true" width="20" height="20" viewBox="0 0 24 24"
    fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">${icons[name]}</svg>`
}

export function escape(text) {
  return text.replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;').replaceAll('"', '&quot;')
}

export function codeBlock(source, lang, t, label = lang) {
  const code = source.trimEnd()
  const html = hljs.getLanguage(lang) ? hljs.highlight(code, { language: lang }).value : escape(code)
  const copy = t('Copy code', '复制代码')
  return `<div class="code-block">
    <div class="code-head">${escape(label)}<button type="button" class="copy-code" aria-label="${copy}" title="${copy}">
      ${icon('copy')}${icon('check')}</button></div>
    <pre><code data-language="${escape(lang)}">${html}</code></pre></div>`
}

export function choices(name, title, items) {
  return `<div class="choices" role="group" aria-label="${title}">${items.map(([id, label], i) =>
    `<button type="button" data-set="${name}" value="${id}" aria-pressed="${i === 0}">${label}</button>`).join('')}</div>`
}

export function panels(name, items) {
  return `<div class="panels" aria-live="polite">${items.map(([id, , body], i) =>
    `<div data-show="${name}" data-value="${id}"${i ? ' hidden' : ''}>${body}</div>`).join('')}</div>`
}

export function more(url, text) {
  return `<a class="more" href="${url}">${text}${icon('next')}</a>`
}
