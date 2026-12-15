// Draw the hero from the project's mark. Each plate can move independently on scroll.
function repeat(count, draw) {
  return Array.from({ length: count }, (_, i) => draw(i)).join('')
}

export function waves() {
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1680 800" preserveAspectRatio="none">
    <defs>
      <linearGradient id="flow"><stop stop-color="#147fff"/><stop offset=".19" stop-color="#2388ff" stop-opacity=".18"/>
        <stop offset=".43" stop-color="#15e9ff"/><stop offset=".66" stop-color="#3176ff"/>
        <stop offset=".85" stop-color="#7457ff"/><stop offset="1" stop-color="#ac67ff"/></linearGradient>
      <filter id="blur" x="-25%" y="-50%" width="150%" height="200%"><feGaussianBlur stdDeviation="24"/></filter>
      <path id="line" d="M-10 518C360 925 615 694 975 396S1355 572 1690 223"/>
    </defs>
    <g fill="none" stroke="url(#flow)">
      <use href="#line" stroke-width="26" opacity=".35" filter="url(#blur)"/>
      ${repeat(52, i => {
        const a = i - 18
        return `<path opacity="${(.05 + .32 * Math.exp(-Math.abs(a) / 7)).toFixed(2)}" stroke-width=".9"
          d="M-10 ${518 - 4 * a}C360 ${925 + 6 * a} 615 ${694 - 4 * a} 975 ${396 + a * 3}S1355 ${572 - 7 * a} 1690 ${223 + a * 9}"/>`
      })}
      ${repeat(28, i => `<path opacity=".18" stroke-width="1.2" stroke-dasharray="1 7"
        d="M-10 ${502 + 9 * i}Q380 ${973 - i * 11} 985 ${444 + i * 3}T1690 ${123 + i * 7}"/>`)}
    </g></svg>`
}

const face = 'M160 236 341 137Q370 121 399 137L580 236Q609 252 580 268L399 367Q370 383 341 367L160 268Q131 252 160 236Z'
const lip = 'M145.5 252Q145.5 260 160 268L341 367Q370 383 399 367L580 268Q594.5 260 594.5 252'
const side = lip + 'v24Q594.5 284 580 292L399 391Q370 407 341 391L160 292Q145.5 284 145.5 276Z'

function plate(index) {
  const top = index === 0
  const color = ['#63edff', '#15cdff', '#3b6cff', '#9c64ff'][index]
  return `<g transform="translate(0 ${index * 49})">
    <path d="${lip}" stroke="${color}" fill="none" stroke-width="21" opacity=".75" filter="url(#haze)" transform="translate(0 19)"/>
    <path d="${side}" fill="url(#edge)" stroke="${color}" stroke-width="1.3"/>
    <path d="${side}" fill="url(#polish)"/>
    <path d="${lip}" fill="none" stroke="${color}" stroke-width="3" transform="translate(0 21)"/>
    <path d="${lip}" fill="none" stroke="white" stroke-opacity=".8" transform="translate(0 22)"/>
    <path d="${lip}" fill="none" stroke="#020625" stroke-width="5" opacity=".5" transform="translate(0 13)"/>
    <path d="${face}" fill="url(#${top ? 'glass' : 'under'})" stroke="url(#rim)" stroke-width="2.4"/>
    <use href="#inset" fill="none" stroke="${color}" stroke-opacity=".65"/>
    <path d="${lip}" fill="none" stroke="url(#rim)" stroke-width="2.5"/>
    <path d="M183 294l64 35m310-35-64 35" stroke="${color}" stroke-width="5" stroke-dasharray="1 5"/>
    <path d="M287 350l30 16m135-16-30 16" stroke="white" stroke-width="3" stroke-dasharray="2 8"/>
    <use href="#shine" x="370" y="397" opacity=".65"/>
    ${top ? '' : `<path d="${lip}" transform="translate(0 -20)" fill="none" stroke="${color}" stroke-width="12" filter="url(#light)"/>`}
  </g>`
}

export function chip(mark) {
  const symbol = mark.match(/<g id="mark">[\s\S]*?<\/g>/)[0].replaceAll(/ fill="[^"]+"/g, '')
  const leads = ['M262 202 147 139H72', 'M478 202 593 139h75', 'M262 472 147 535H72', 'M478 472 593 535h75']
  const colors = ['#28f4e0', '#61baff', '#45bfff', '#b491ff']
  return `<svg class="chip" aria-hidden="true" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 740 640" fill="none">
  <defs>
    <filter id="haze" x="-60%" y="-80%" width="220%" height="260%"><feGaussianBlur stdDeviation="18"/></filter>
    <filter id="light" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="6"/></filter>
    <radialGradient id="aura"><stop stop-color="#2448ff"/><stop offset=".5" stop-color="#4a53ff" stop-opacity=".34"/><stop offset="1" stop-color="#4414ff" stop-opacity="0"/></radialGradient>
    <linearGradient id="glass" x1=".13" x2=".88" y1=".09" y2=".9">
      <stop stop-color="#52fff7"/><stop offset=".21" stop-color="#06b3ed"/><stop offset=".53" stop-color="#1464ff"/>
      <stop offset=".76" stop-color="#4c35ef"/><stop offset="1" stop-color="#d88aff"/>
    </linearGradient>
    <linearGradient id="under" x1="0" x2="1"><stop stop-color="#0b91d5"/><stop offset=".24" stop-color="#0a306e"/>
      <stop offset=".53" stop-color="#0a1064"/><stop offset=".78" stop-color="#170f81"/><stop offset="1" stop-color="#734cff"/></linearGradient>
    <linearGradient id="rim"><stop stop-color="#a5ffff"/><stop offset=".38" stop-color="#58dfff"/>
      <stop offset=".51" stop-color="white"/><stop offset=".7" stop-color="#a497ff"/><stop offset="1" stop-color="#fae4ff"/></linearGradient>
    <linearGradient id="edge">
      <stop stop-color="#38e4ff"/><stop offset=".09" stop-color="#0863af"/><stop offset=".38" stop-color="#041c58"/>
      <stop offset=".5" stop-color="#3379ff"/><stop offset=".6" stop-color="#110d63"/><stop offset=".94" stop-color="#551dfd"/><stop offset="1" stop-color="#b389ff"/></linearGradient>
    <linearGradient id="polish">
      ${[0,.014,.11,.19,.3,.41,.47,.49,.5,.55,.77,.79,.9,.96,.99,1].map((s, i) =>
        `<stop offset="${s}" stop-color="white" stop-opacity="${[.55,0,.18,0,0,.09,0,.44,.08,0,0,.13,0,0,.4,.2][i]}"/>`).join('')}
    </linearGradient>
    <linearGradient id="white" x2=".7" y2="1"><stop stop-color="#c6ffff"/><stop offset=".49" stop-color="#fff"/><stop offset="1" stop-color="#91d8ff"/></linearGradient>
    <path id="inset" d="${face}" transform="translate(370 252) scale(.94) translate(-370 -252)"/>
    <clipPath id="mask"><path d="${face}"/></clipPath>
    <pattern id="lattice" patternUnits="userSpaceOnUse" width="42" height="23">
      <path d="m0 0 42 23M42 0 0 23" stroke="#acffff" opacity=".14" stroke-width=".7"/>
      <circle cx="21" cy="11.5" r="1" fill="#ccffff" opacity=".6"/>
    </pattern>
    <g id="shine"><ellipse rx="24" ry="6" fill="white" opacity=".48" filter="url(#light)"/>
      <path d="M-34 0 -2 -1 0-6 2-1 34 0 2 1 0 6-2 1Z" fill="white"/></g>
    ${symbol}
    <style>@keyframes pulse { to { stroke-dashoffset: -430 } }
      @media (prefers-reduced-motion: no-preference) { .pulse { animation: pulse 4s linear infinite } }</style>
  </defs>
  <ellipse cx="370" cy="363" rx="370" ry="270" fill="url(#aura)"/>
  <ellipse cx="370" cy="523" rx="160" ry="29" fill="#490bff" filter="url(#haze)" opacity=".48"/>
  <path d="M370 25V620M35 153l670 368M35 521l670-368" stroke="#71bbff" stroke-opacity=".33" stroke-dasharray="2 7"/>
  ${leads.map((d, i) => `<path d="${d}" stroke="${colors[i]}" stroke-width="1.4" opacity=".8"/>
    <path d="${d}" stroke="${colors[i]}" stroke-width="7" opacity=".5" filter="url(#light)"/>
    <path d="${d}" stroke="white" stroke-dasharray="14 201" stroke-width="2" class="pulse"/>`).join('')}
  ${[3,2,1].map(index => `<g class="deck" style="--level:${index - 1}">${plate(index)}</g>`).join('')}
  <g class="deck" style="--level:-1">
  ${plate(0)}
  <g clip-path="url(#mask)">
    <path d="${face}" fill="url(#lattice)"/>
    <path d="M44 380 434 57H617L212 410Z" fill="white" opacity=".09"/>
    <path d="${face}" fill="none" stroke="#78faff" stroke-width="13" filter="url(#light)" opacity=".6"/>
  </g>
  <g transform="translate(370 251) matrix(1.44 -.33 .31 1.03 0 0) translate(-67 -64)">
    <use href="#mark" fill="#002484" filter="url(#light)" transform="translate(0 12)"/>
    <use href="#mark" fill="#1ea9ff" transform="translate(0 6)"/>
    <use href="#mark" fill="url(#white)" stroke="white" stroke-width="1.4"/>
  </g>
  <use href="#shine" x="147" y="250"/><use href="#shine" x="403" y="139"/>
  </g>
  </svg>`
}
