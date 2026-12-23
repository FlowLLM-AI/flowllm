function choose(group, value) {
  for (const button of all(`[data-set="${group}"]`)) {
    button.setAttribute('aria-pressed', String(button.value === value))
  }
  for (const panel of all(`[data-show="${group}"]`)) panel.hidden = panel.dataset.value !== value
  if (group === 'client') {
    for (const port of all('[data-client]')) port.classList.toggle('active', port.dataset.client === value)
    select('.server').hidden = value === 'sdk'
    select('.embedded').hidden = value !== 'sdk'
    select('[data-set="stage"][value="entry"]').textContent = value.toUpperCase()
    choose('stage', 'entry')
  }
}
for (const button of all('[data-set]')) button.onclick = () => choose(button.dataset.set, button.value)
for (const port of all('[data-client]')) port.onclick = () => choose('client', port.dataset.client)

const motion = select('.motion')
motion.onclick = () => {
  const paused = select('.visual').classList.toggle('paused')
  motion.setAttribute('aria-label', paused ? translate('Play animation', '播放动画') : translate('Pause animation', '暂停动画'))
}

const compact = matchMedia('(max-width:720px)')
function arrangeDirectory() {
  all('.directory details').forEach((section, i) => { section.open = !compact.matches || i === 0 })
}
compact.onchange = arrangeDirectory
arrangeDirectory()
