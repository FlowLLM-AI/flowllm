import assert from 'node:assert/strict'
import { mkdtempSync, mkdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { test } from 'node:test'
import { pathToFileURL } from 'node:url'
import { buildSite } from '@flowllm-ai/docs'

function fixture(t) {
  const dir = mkdtempSync(join(tmpdir(), 'docs-site-'))
  t.after(() => rmSync(dir, { recursive: true, force: true }))
  writeFileSync(join(dir, 'pyproject.toml'), '[project]\nrequires-python = ">=3.12"\n')
  for (const lang of ['en', 'zh']) {
    mkdirSync(join(dir, 'docs', lang), { recursive: true })
    writeFileSync(join(dir, 'docs', lang, 'guide.md'), '# Guide\n\n## Start\n\n## Start\n')
  }
  const config = {
    name: 'Example', themeKey: 'example-theme', repo: 'https://github.com/example/docs',
    homepage: 'https://example.github.io/docs/', title: t => t('Guide', '指南'),
    rootHome: 'en', prefix: lang => lang + '/', pairedLinks: false, landingScript: false,
    navigation: () => ({ tabs: [{ id: 'start', title: 'Start', groups: [{ title: 'Intro', keys: ['guide'] }] }] }),
    route: ({ prefix, folder }) => ({ file: folder + 'guide.md', url: prefix + 'guide' }),
    landing: (page, site, link) => `<main id="main"><a href="${link('guide')}">Guide</a></main>`,
    footer: () => [],
  }
  return {
    build: overrides => buildSite(pathToFileURL(dir), { ...config, ...overrides }),
    read: file => readFileSync(join(dir, 'website/dist', file), 'utf8'),
  }
}

test('a consumer can serve an English root, language homes and extensionless guides', t => {
  const { build, read } = fixture(t)
  build()
  assert.match(read('index.html'), /href="en\/guide"/)
  assert.match(read('zh/guide.html'), /hreflang="en" href="\.\.\/en\/guide"/)
  assert.match(read('en/guide.html'), /id="start-1"/)
  assert.match(read('search/zh.json'), /zh\/guide#start-1/)
  assert.ok(read('assets/home.css').includes('.hero'))
  assert.ok(read('assets/site.js').includes('openSearch'))
})

test('invalid routes and incomplete translations fail before deployment', t => {
  const { build } = fixture(t)
  assert.throws(() => build({ prefix: () => 'same/' }), /Duplicate output/)
  assert.throws(() => build({ prefix: () => '../' }), /Invalid route/)
  assert.throws(() => build({ pairedLinks: true }), /title and language link/)
})
