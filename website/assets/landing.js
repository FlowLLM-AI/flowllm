import { all, choose, select } from './site.js'

document.addEventListener('docs:choose', ({ detail: { group, value } }) => {
  if (group === 'client') {
    for (const port of all('[data-client]')) port.classList.toggle('active', port.dataset.client === value)
    select('.server').hidden = value === 'sdk'
    select('.embedded').hidden = value !== 'sdk'
    select('[data-set="stage"][value="entry"]').textContent = value.toUpperCase()
    choose('stage', 'entry')
  }
})
for (const port of all('[data-client]')) port.onclick = () => choose('client', port.dataset.client)

const compact = matchMedia('(max-width:720px)')
function arrangeDirectory() {
  all('.directory details').forEach((section, i) => { section.open = !compact.matches || i === 0 })
}
compact.onchange = arrangeDirectory
arrangeDirectory()
