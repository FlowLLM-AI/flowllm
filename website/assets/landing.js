const buttons = all('[data-demo]')
for (const control of buttons) {
  control.onclick = () => {
    const target = control.dataset.demo
    for (const button of all('.switcher button')) button.setAttribute('aria-pressed', String(button.dataset.demo === target))
    for (const panel of all('[data-panel]')) panel.hidden = panel.dataset.panel !== target
  }
}

const visual = select('.visual')
const steps = all('.trace li')
const reduce = matchMedia('(prefers-reduced-motion: reduce)')
const wide = matchMedia('(min-width:861px)')
let scheduled = false
function updateScene() {
  scheduled = false
  const distance = reduce.matches ? 0 : Math.min(1, Math.max(0, scrollY / innerHeight * 1.8))
  visual.style.setProperty('--spread', distance * (wide.matches ? 48 : 25) + 'px')
  visual.style.transform = `scale(${1 + distance * (wide.matches ? .09 : .025)})`
  const active = steps.findLast(step => step.getBoundingClientRect().top < innerHeight * .46) ?? steps[0]
  for (const step of steps) step.classList.toggle('current', step === active)
}
function scheduleScene() {
  if (!scheduled) requestAnimationFrame(updateScene)
  scheduled = true
}
window.addEventListener('scroll', scheduleScene, { passive:true })
window.addEventListener('resize', scheduleScene)
reduce.onchange = scheduleScene
updateScene()
