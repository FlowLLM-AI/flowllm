import MarkdownIt from 'markdown-it'
import Slugger from 'github-slugger'
import { codeBlock } from './ui.mjs'

const example = /^<!-- example (\w+) -->\s*$/
const md = new MarkdownIt({ html: true }).disable('html_inline')
// Add search anchors only after validating the original markup.
md.renderer.rules.html_block = (tokens, i) => {
  const html = tokens[i].content
  if (example.test(html)) return ''
  if (/<(?!\/?(?:details|summary|code)>)/.test(html)) throw Error('Unexpected HTML in documentation')
  if (tokens[i].meta?.detailId) return html.replace('<details>', `<details id="${tokens[i].meta.detailId}">`)
  return html
}
md.renderer.rules.fence = (tokens, i, options, env) => codeBlock(tokens[i].content, tokens[i].info, env.t)
md.renderer.rules.table_open = () => '<div class="table-wrap"><table>'
md.renderer.rules.table_close = () => '</table></div>'

export function renderMarkdown(text) {
  return new MarkdownIt().render(text)
}

export function parse(page, config, destination) {
  const slugger = new Slugger()
  page.examples = {}
  const ids = new Set()
  function slug(title) {
    const base = config.headingId ? config.headingId(title) : slugger.slug(title)
    let id = base
    for (let n = 1; ids.has(id); n++) id = base + '-' + n
    ids.add(id)
    return id
  }
  if (config.headingId) page.titleId = slug(page.title)
  const tokens = md.parse(page.body, page)
  page.toc = []
  page.anchors = []
  page.search = []
  function section(title, id) {
    const entry = { title: page.title, section: title, url: id ? page.url + '#' + id : page.url, text: '' }
    page.search.push(entry)
    return entry
  }
  let current = section('', '')
  let detailCount = 0
  const parents = []
  for (const [i, token] of tokens.entries()) {
    if (token.type === 'html_block' && example.test(token.content)) {
      const [, name] = token.content.match(example)
      const block = tokens[i + 1]
      if (block?.type !== 'fence' || name in page.examples) throw Error('Invalid example ' + name + ' in ' + page.file)
      page.examples[name] = block.content.trimEnd()
    } else if (token.type === 'html_block') {
      const summary = token.content.match(/^<details>\s*<summary>(.+)<\/summary>\s*$/)
      if (summary) {
        parents.push(current)
        const detailId = 'example-' + ++detailCount
        token.meta = { detailId }
        current = section(summary[1].replace(/<\/?code>/g, ''), detailId)
      } else if (token.content.trim() === '</details>' && parents.length) {
        current = parents.pop()
      } else {
        throw Error('Check details and summary in ' + page.file)
      }
    }
    if (token.type === 'heading_open') {
      const title = tokens[i + 1].children.map(item => item.content).join('')
      const id = slug(title)
      token.attrSet('id', id)
      page.toc.push({ title, id, tag: token.tag })
      config.heading?.(page, page.toc.at(-1), tokens[i + 3]?.type === 'paragraph_open' && tokens[i + 4])
      current = section(title, id)
    }
    for (const child of token.children ?? []) {
      const attr = child.type === 'image' ? 'src' : 'href'
      const url = child.attrGet(attr)
      if (url) child.attrSet(attr, destination(page, url))
    }
    if (token.type === 'inline' && tokens[i - 1]?.type !== 'heading_open') {
      current.text += token.children.map(child => child.content).join('') + ' '
    }
    if (token.type === 'fence') current.text += token.content + ' '
  }
  if (parents.length) throw Error('Unclosed details in ' + page.file)
  page.article = md.renderer.render(tokens, md.options, page)
}
