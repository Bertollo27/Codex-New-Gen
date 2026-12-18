// LA FOTO DEL PEZZO, PROVVISORIA: un disegno fermo al posto della foto dal modello (F30) e del visore 3D comune,
// finché non entrano. Solo disegno: colori e forme arrivano già decisi dall'azione (la variante col suo colore).
import type { PezzoVista, Variante } from '../../forme/pezzi.ts'

function tono(hex: string, f: number) {
  const n = parseInt(hex.slice(1), 16)
  const c = [(n >> 16) & 255, (n >> 8) & 255, n & 255].map((v) => Math.max(0, Math.min(255, Math.round(f >= 1 ? v + (255 - v) * (f - 1) : v * f))))
  return '#' + c.map((v) => v.toString(16).padStart(2, '0')).join('')
}
const crepe = (on: boolean, x: number, y: number) => on ? `<path d="M${x} ${y} l12 4 l6 -5 l10 6 M${x + 30} ${y - 6} l-8 8 l5 6" stroke="#1a1210" stroke-width="1.4" fill="none" opacity=".8"/>` : ''

function svg(v: Variante, tipo: string): string {
  const rov = v.condizione === 'trascurato' || v.condizione === 'in rovina'
  const base = rov ? tono(v.colore, 0.85) : v.colore
  const scu = tono(base, 0.68), scu2 = tono(base, 0.5), chi = tono(base, 1.18), met = v.coloreMetallo
  let s = '<ellipse cx="100" cy="140" rx="80" ry="9" fill="#000" opacity=".35"/>'
  if (tipo === 'tavolo' || tipo === 'panca') {
    const pan = tipo === 'panca', sp = v.forma === 'lastra' || v.forma === 'bordo a gradino' ? 11 : 6, y0 = pan ? 18 : 0
    s += `<g data-parte="gambe"><rect x="34" y="${66 + y0}" width="6" height="${44 - y0 * 0.6}" fill="${scu2}"/><rect x="150" y="${54 + y0}" width="6" height="${40 - y0 * 0.5}" fill="${scu2}"/></g>`
    if (v.forma === 'assi tonde' || v.forma === 'bordo tondo') {
      s += `<g data-parte="piano"><path d="M22 ${62 + y0} a78 26 0 0 0 156 0 v${sp} a78 26 0 0 1 -156 0z" fill="${scu}"/><ellipse cx="100" cy="${62 + y0}" rx="78" ry="26" fill="${base}"/>`
      if (v.famiglia === 'legno') for (let k = 1; k < 5; k++) s += `<line x1="${22 + k * 31}" y1="${40 + y0 + Math.abs(2.5 - k) * 3}" x2="${22 + k * 31}" y2="${84 + y0 - Math.abs(2.5 - k) * 3}" stroke="${scu2}" stroke-width="1.2"/>`
      s += '</g>'
    } else {
      s += `<g data-parte="piano"><polygon points="30,${60 + y0} 150,${48 + y0} 175,${70 + y0} 55,${84 + y0}" fill="${base}"/><polygon points="55,${84 + y0} 175,${70 + y0} 175,${70 + y0 + sp} 55,${84 + y0 + sp}" fill="${scu}"/><polygon points="30,${60 + y0} 55,${84 + y0} 55,${84 + y0 + sp} 30,${60 + y0 + sp}" fill="${scu2}"/>`
      if (v.famiglia === 'legno') for (let k = 1; k < (pan ? 3 : 5); k++) { const i = k / (pan ? 3 : 5); s += `<line x1="${30 + 120 * i}" y1="${60 + y0 - 12 * i}" x2="${55 + 120 * i}" y2="${84 + y0 - 14 * i}" stroke="${scu2}" stroke-width="1.3"/>` }
      if (v.forma === 'bordo a gradino') s += `<polygon points="55,${88 + y0} 175,${74 + y0} 175,${76 + y0} 55,${90 + y0}" fill="${chi}"/>`
      s += crepe(rov, 70, 66 + y0) + '</g>'
    }
    s += `<g data-parte="gambe"><rect x="58" y="${90 + y0}" width="7" height="${48 - y0}" fill="${scu}"/><rect x="165" y="${76 + y0}" width="7" height="${50 - y0 * 0.9}" fill="${scu}"/></g>`
    s += `<g data-parte="traverse"><polygon points="65,118 165,106 165,110 65,122" fill="${scu2}"/></g>`
  } else if (tipo === 'sedia') {
    const alto = v.forma === 'schienale alto'
    s += `<g data-parte="gambe"><rect x="73" y="84" width="5" height="40" fill="${scu2}"/><rect x="128" y="78" width="5" height="40" fill="${scu2}"/></g>`
    s += `<g data-parte="schienale"><polygon points="70,${alto ? 12 : 36} 130,${alto ? 6 : 30} 130,76 70,82" fill="${scu}"/>`
    for (let k = 1; k < 4; k++) s += `<line x1="${70 + k * 15}" y1="${(alto ? 12 : 36) - k * 1.5 + 6}" x2="${70 + k * 15}" y2="${82 - k * 1.5}" stroke="${scu2}" stroke-width="2"/>`
    if (v.finitura === 'dipinto') s += `<rect x="80" y="${alto ? 22 : 44}" width="40" height="8" fill="#c9a24a" opacity=".8"/>`
    s += `</g><g data-parte="seduta"><polygon points="70,80 130,74 147,92 87,99" fill="${base}"/><polygon points="87,99 147,92 147,97 87,104" fill="${scu}"/>${crepe(rov, 92, 86)}</g>`
    s += `<g data-parte="gambe"><rect x="88" y="101" width="6" height="36" fill="${scu}"/><rect x="141" y="95" width="6" height="36" fill="${scu}"/></g>`
  } else if (tipo === 'botte') {
    const h = v.forma === 'piccola' ? 60 : 90, y1 = 130 - h
    s += `<g data-parte="doghe"><path d="M60 ${y1} Q48 ${y1 + h / 2} 60 130 L140 130 Q152 ${y1 + h / 2} 140 ${y1} Z" fill="${base}"/>`
    for (let k = 1; k < 6; k++) s += `<path d="M${60 + k * 13.3} ${y1 + 2} Q${56 + k * 14.6} ${y1 + h / 2} ${60 + k * 13.3} 128" stroke="${scu2}" stroke-width="1.2" fill="none"/>`
    s += `<ellipse cx="100" cy="${y1}" rx="40" ry="10" fill="${chi}"/><ellipse cx="100" cy="${y1}" rx="34" ry="7" fill="${scu}"/>${crepe(rov, 70, y1 + 30)}</g>`
    s += `<g data-parte="cerchi"><path d="M56 ${y1 + h * 0.2} Q100 ${y1 + h * 0.2 + 12} 144 ${y1 + h * 0.2}" stroke="${met}" stroke-width="5" fill="none"/><path d="M55 ${y1 + h * 0.8} Q100 ${y1 + h * 0.8 + 12} 145 ${y1 + h * 0.8}" stroke="${met}" stroke-width="5" fill="none"/></g>`
  } else if (tipo === 'cassa') {
    s += `<g data-parte="assi"><polygon points="40,60 130,50 165,68 75,80" fill="${chi}"/><polygon points="75,80 165,68 165,120 75,134" fill="${base}"/><polygon points="40,60 75,80 75,134 40,112" fill="${scu}"/>`
    for (let k = 1; k < 4; k++) s += `<line x1="75" y1="${80 + k * 13.5}" x2="165" y2="${68 + k * 13}" stroke="${scu2}" stroke-width="1.3"/>`
    s += crepe(rov, 95, 100) + `</g><g data-parte="rinforzi"><polygon points="75,80 85,79 85,134 75,134" fill="${met}"/><polygon points="155,69 165,68 165,120 155,122" fill="${met}"/>${v.forma === 'rinforzata' ? `<polygon points="75,104 165,92 165,98 75,110" fill="${met}"/>` : ''}</g>`
    if (v.condizione === 'in rovina') s += '<polygon points="110,74 140,70 132,84" fill="#120d0b"/>'
  } else if (tipo === 'letto') {
    s += `<g data-parte="telaio"><polygon points="25,74 150,60 180,82 55,98" fill="${base}"/><polygon points="55,98 180,82 180,96 55,112" fill="${scu}"/><polygon points="25,74 55,98 55,112 25,88" fill="${scu2}"/>`
    if (v.forma === 'baldacchino') s += `<rect x="25" y="14" width="5" height="62" fill="${scu}"/><rect x="176" y="20" width="5" height="64" fill="${scu}"/><polygon points="25,14 150,4 181,20 56,32" fill="#7a2e24" opacity=".75"/>`
    s += `</g><g data-parte="materasso"><polygon points="30,70 148,57 174,78 56,93" fill="${v.forma === 'paglia' ? '#c9b06a' : '#c9b99a'}"/><polygon points="56,93 174,78 174,84 56,99" fill="#9b8c70"/>${v.forma !== 'paglia' ? '<polygon points="35,72 65,69 75,80 45,84" fill="#eae2cf"/>' : ''}</g>`
  } else if (tipo === 'porta') {
    s += `<g data-parte="telaio"><rect x="52" y="10" width="96" height="130" fill="${scu2}"/></g><g data-parte="assi"><rect x="60" y="16" width="80" height="124" fill="${base}"/>`
    for (let k = 1; k < 5; k++) s += `<line x1="${60 + k * 16}" y1="16" x2="${60 + k * 16}" y2="140" stroke="${scu2}" stroke-width="1.5"/>`
    if (v.condizione === 'in rovina') s += '<polygon points="92,60 120,52 126,90 98,98" fill="#120d0b"/>'
    s += `</g><g data-parte="ferramenta"><rect x="62" y="34" width="52" height="7" fill="${met}"/><rect x="62" y="110" width="52" height="7" fill="${met}"/><circle cx="128" cy="80" r="4" fill="${met}"/>${v.forma === 'rinforzata' ? `<rect x="62" y="72" width="70" height="6" fill="${met}"/>` : ''}</g>`
  } else if (tipo === 'scala') {
    s += `<g data-parte="cosciali"><polygon points="40,138 150,18 160,24 52,140" fill="${scu}"/><polygon points="70,140 170,30 178,36 80,140" fill="${scu2}"/></g><g data-parte="gradini">`
    for (let k = 0; k < 8; k++) { const x = 52 + k * 13.5, y = 128 - k * 14.5; s += `<polygon points="${x},${y} ${x + 28},${y - 2} ${x + 30},${y + 3} ${x + 2},${y + 5}" fill="${base}"/>` }
    s += '</g>'
  } else if (tipo === 'trave') {
    s += `<g data-parte="trave"><polygon points="20,80 160,52 180,62 40,92" fill="${base}"/><polygon points="40,92 180,62 180,78 40,108" fill="${scu}"/><polygon points="20,80 40,92 40,108 20,96" fill="${scu2}"/>${v.forma === 'grezza' ? `<path d="M50 88 q40 -10 120 -26" stroke="${scu2}" stroke-width="2" fill="none"/>` : ''}</g>`
  } else {
    s += '<g data-parte="lastre">'
    for (let i = 0; i < 3; i++) for (let j = 0; j < 3; j++) {
      const x = 40 + i * 38 + j * 22, y = 60 + j * 22 - i * 10, f = 0.9 + ((i * 7 + j * 3) % 5) * 0.05
      s += `<polygon points="${x},${y} ${x + 36},${y - 9} ${x + 56},${y + 11} ${x + 20},${y + 20}" fill="${tono(base, f)}" stroke="${scu2}" stroke-width="2"/>`
    }
    s += crepe(rov, 80, 78) + crepe(rov, 120, 96) + '</g>'
  }
  return s
}

/** La foto di una variante; «acceso» illumina una parte, «tocca» dice quale parte (o quale punto, in %) si è toccato. */
export function DisegnoPezzo({ v, tipo, acceso, tocca, filtro }: { v: Variante; tipo: PezzoVista['tipo']; acceso?: string | null; filtro?: string
  tocca?: (parte: string | null, punto: { x: number; y: number }) => void }) {
  const html = svg(v, tipo).replace(acceso ? `data-parte="${acceso}"` : '\u0000', `data-parte="${acceso}" class="pz-acceso"`)
  return <svg className="pz-foto" viewBox="0 0 200 150" role="img" aria-label={v.nome} style={filtro ? { filter: filtro } : undefined}
    onClick={tocca ? (e) => {
      const r = e.currentTarget.getBoundingClientRect(), g = (e.target as Element).closest('[data-parte]')
      tocca(g?.getAttribute('data-parte') ?? null, { x: (e.clientX - r.left) / r.width * 100, y: (e.clientY - r.top) / r.height * 100 })
    } : undefined}
    dangerouslySetInnerHTML={{ __html: html }} />
}
