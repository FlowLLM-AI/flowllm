# @flowllm-ai/docs

Build a bilingual, static GitHub Pages site from a Python repository. Use Node.js 22.13 or later. The browser reads the generated HTML, search index, scripts and local fonts from the same site.

The [FlowLLM site](https://github.com/FlowLLM-AI/flowllm/tree/main/website) is a working example. Its `website/build.mjs` calls `buildSite(new URL('../', import.meta.url), config)`. The build reads `pyproject.toml` and paired guides under `docs/en/` and `docs/zh/`. It replaces `website/dist/` on each run.

| Configuration | Responsibility |
| --- | --- |
| `name`, `repo`, `themeKey`, `title(t)` | Supply the brand, GitHub repository, site-specific theme preference and localized title. Set `homepage` when the Python project has no Homepage URL. |
| `navigation(t, lang)` | Return `tabs` with groups of page keys and optional `labels`. Use `t(english, chinese)` to select a label. |
| `route({ key, tab, folder, prefix, lang, t })` | Return a repository-relative `file` and a site-relative `url`. A trailing slash writes an index page. Other routes write an HTML file for clean URLs. |
| `landing(page, site, link)`, `footer(t)` | Render the homepage and supply footer links as pairs of page keys and labels. Use `link(key)` for internal links. |
| `prepare({ read, copy, write })`, `data(t, lang)` | Prepare project assets and optionally return shared or localized page data. Copy only public files. |
| `heading`, `finalize`, `beforeRender` | Collect Markdown metadata, enrich related pages across languages, or validate one language’s examples before rendering. |
| `implementation(page)` | Optionally point to an implementation file or supply a label and an external URL. |
| `assets(page)`, `search` | Add site-local styles and browser modules. A search module exports `load(lang, json)` and returns a function mapping a query to additional results. |

Keep site-specific files under `website/assets/`. The homepage loads `landing.css` and `landing.js`. Set `landingScript: false` if the shared controls suffice. Use `choices` and `panels` for switching examples, `codeBlock` to render copyable code and `chip` with `visual` for the six-link illustration. Rendering hooks accept trusted template HTML. Escape text with `escape`.

## Validate a change

Run these commands in the FlowLLM `website/` directory.

```sh
npm ci --ignore-scripts
npm run build
npm test
npm pack --workspace @flowllm-ai/docs --dry-run
```

To test an unpublished candidate, pack it into a temporary directory with `npm pack --workspace @flowllm-ai/docs --pack-destination "$TMPDIR"`. Install the archive in a disposable consumer checkout with `npm install --no-save --package-lock=false /path/to/archive.tgz`. Run that site’s build and tests. Keep local paths and archives out of commits.
