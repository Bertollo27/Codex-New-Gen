// La SCENA del tool a bolle: disegna bolle, petali, legami e percorsi in una schermata (Mappa o Glifo) e la fa vivere
// (movimento morbido, fiore che si apre dove c'è spazio, petali che diventano puntini quando il cursore si allontana).
// Solo presentazione: cosa c'è, quali petali nascono, il fuoco e cosa si apre li decide il server (bolle.*, fuoco.*);
// i gesti diventano azioni attraverso le funzioni che riceve.
// Ripresa dalla demo «Bolle e petali in Mappa e Glifo» approvata da Nico il 14/12/2026.

import { ICONE_PETALI } from './icone.ts'
import type { Bolla, Fuoco, LegameBolle, MondoBolle, Petalo } from '../../../condiviso/tipi.ts'

export type Vista = 'mappa' | 'glifo'
/** Quello che la scena disegna adesso: arriva dalla pagina, che lo chiede al server. */
export interface Dati {
  mondo: MondoBolle; fuoco: Fuoco; petali: Petalo[]
  spente: Set<string>; legamiSpenti: Set<string> // filtri comuni: categorie e tipi di legame nascosti
  soglia: 1 | 2 | 3; sempre: Set<string> // solo Mappa: grado minimo dei legami e categorie che passano sempre
}
/** I gesti, che la pagina trasforma in azioni. */
export interface Gesti {
  metti(id: string): void
  apri(petalo: string, giro: number, chiudi?: boolean): void
  indietro(): void
  scrivi(petalo: string, campo: 'n' | 't', testo: string): void
  aggiungi(petalo: string): void
  scheda(id: string, sezione?: string): void // doppio clic: apre la scheda in Bacheca (alla sezione, se data)
}

const M = 10 // la Mappa è in metri: 10 punti della tela per metro
const SVG = 'http://www.w3.org/2000/svg'
const icona = (k: string) => `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${ICONE_PETALI[k] ?? 'M12 8a4 4 0 1 0 0 8a4 4 0 1 0 0-8'}"/></svg>`
const esc = (s: string) => s.replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]!)

interface Corpo {
  id: string; el: HTMLDivElement; x: number; y: number; vx: number; vy: number; r: number; rt: number; tx: number; ty: number
  liv?: number; padre?: string; colore?: string; vivo?: boolean; cx?: number; cy?: number; cx0?: number; cy0?: number
}

export function creaScena(el: HTMLElement, vista: Vista, gesti: Gesti, avviso: HTMLElement) {
  let d: Dati | null = null
  let tutti = new Map<string, Bolla>()
  const svg = document.createElementNS(SVG, 'svg'); svg.setAttribute('class', 'fondo'); el.prepend(svg)
  const corpi = new Map<string, Corpo>(), cam = { x: 500, y: 350, k: 1 }, camT = { x: 500, y: 350, k: 1 }
  let W = 0, H = 0, fit = 1, mx = -1e4, my = -1e4, firma = '', ang = 0, vicino = true
  let giu: { id?: string } | null = null, tira: string | null = null, tiraC: { x: number; y: number; w: number; h: number } | null = null
  const rag: Record<string, number> = {}, dim: Record<string, { w: number; h: number }> = {}
  const misura = () => { W = el.clientWidth; H = el.clientHeight; fit = Math.min(W / 1000, H / 700) }
  const ro = new ResizeObserver(misura); ro.observe(el); misura()
  const aS = (x: number, y: number, c = cam) => ({ x: (x - c.x) * c.k * fit + W / 2, y: (y - c.y) * c.k * fit + H / 2 })
  const pos = (id: string) => {
    const e = tutti.get(id)
    if (!e) return null
    if (e.f === 'luogo') return vista === 'glifo' ? { x: e.glifo.x, y: e.glifo.y - (e.glifo.r ?? 0) } : e.mappa ? { x: e.mappa.x * M + 14, y: e.mappa.y * M + 14 } : null
    return vista === 'glifo' ? { x: e.glifo.x, y: e.glifo.y } : e.mappa ? { x: e.mappa.x * M, y: e.mappa.y * M } : null
  }
  const nascosta = (id: string) => { const e = tutti.get(id)!; return e.f !== 'luogo' && !!d?.spente.has(e.f) && id !== d.fuoco.id }
  const colFam = (f: string) => d?.mondo.categorie.find((c) => c.id === f)?.colore ?? '#777'

  function corpo(id: string, cls: string, txt: string, c: string): Corpo {
    let b = corpi.get(id)
    if (b) return b
    const div = document.createElement('div'); div.className = 'b ' + cls; div.dataset.id = id; div.style.setProperty('--c', c)
    div.innerHTML = '<span class="t"></span>'; div.querySelector('.t')!.textContent = txt; el.appendChild(div)
    b = { id, x: W / 2, y: H / 2, vx: 0, vy: 0, r: 2, rt: 20, el: div, tx: 0, ty: 0 }; corpi.set(id, b); return b
  }
  function corpoPetalo(p: Petalo, da: { x: number; y: number }): Corpo {
    const b = corpo(p.id, 'pet' + (p.k === 'nar' && vista !== 'mappa' ? ' nar' : ''), p.nome, p.colore)
    if (vista === 'mappa') { if (!b.el.dataset.ic) { b.el.dataset.ic = '1'; b.el.querySelector('.t')!.innerHTML = icona(p.icona); b.el.title = p.nome } return b }
    if (b.x === W / 2 && b.y === H / 2) { b.x = da.x; b.y = da.y }
    if (!b.el.querySelector('.corpo')) {
      const c = document.createElement('div'); c.className = 'corpo'
      c.innerHTML = '<h3 data-f="n" contenteditable="true" spellcheck="false"></h3><div contenteditable="true" spellcheck="false" data-f="t"></div><div class="mini"><button type="button" data-a="figlio">+ petalo</button></div>'
      let tempo: ReturnType<typeof setTimeout>
      c.addEventListener('input', (ev) => {
        const t = ev.target as HTMLElement, f = t.dataset.f as 'n' | 't' | undefined
        if (!f) return
        clearTimeout(tempo); tempo = setTimeout(() => gesti.scrivi(p.id, f, t.textContent ?? ''), 400)
      })
      b.el.appendChild(c)
    }
    const h = b.el.querySelector<HTMLElement>('h3')!, t = b.el.querySelector<HTMLElement>('[data-f=t]')!
    const nome = p.nome.replace(/ · \d+$/, '')
    if (document.activeElement !== h && h.textContent !== nome) h.textContent = nome
    if (document.activeElement !== t && t.textContent !== p.testo) t.textContent = p.testo
    b.el.querySelector('.t')!.textContent = p.nome
    return b
  }

  // dove guarda la camera: sul focus, se in questa schermata ha un posto; altrimenti resta dov'era
  function camera() {
    const f = d?.fuoco.id, e = f ? tutti.get(f) : undefined
    if (!f || !e) { Object.assign(camT, { x: 500, y: 350, k: 1 }); avviso.classList.remove('on'); return }
    const p = pos(f)
    if (!p) { avviso.textContent = `${e.nome} non ha un posto sulla ${vista === 'mappa' ? 'Mappa' : 'tela'}${d!.mondo.percorsi[f] ? ': guarda il suo percorso' : ''}`; avviso.classList.add('on'); return }
    avviso.classList.remove('on')
    if (e.f === 'luogo') {
      if (vista === 'glifo') Object.assign(camT, { x: e.glifo.x, y: e.glifo.y, k: Math.min(1.6, 300 / (e.glifo.r ?? 100)) })
      else if (e.mappa) { const w = (e.mappa.w ?? 0) * M, h = (e.mappa.h ?? 0) * M; Object.assign(camT, { x: e.mappa.x * M + w / 2, y: e.mappa.y * M + h / 2, k: Math.min(1.8, 560 / Math.max(w, h * 1.4)) }) }
    } else {
      // la vista segue la bolla in focus: bolla e petali restano fermi e leggibili al centro
      const kk = vista === 'glifo' ? 1.25 : 1.5
      Object.assign(camT, { x: p.x, y: p.y, k: kk })
    }
  }
  // dove c'è più spazio attorno al fiore (con la camera d'arrivo): lontano dalle altre bolle e dai bordi
  function libero(c: { x: number; y: number }, r0: number) {
    let best = 0, bs = -1e9
    for (let i = 0; i < 36; i++) {
      const a = i / 36 * 2 * Math.PI, R = r0 + 150, px = c.x + Math.cos(a) * R, py = c.y + Math.sin(a) * R
      let sc = Math.min(px, W - px, py - 40, H - py) * 1.5
      for (const [id] of tutti) { if (id === d!.fuoco.id) continue; const q0 = pos(id); if (!q0) continue; const q = aS(q0.x, q0.y, camT); sc -= Math.max(0, 170 - Math.hypot(q.x - px, q.y - py)) * 1.3 }
      if (sc > bs) { bs = sc; best = a }
    }
    return best
  }
  let cartinaDi: { p: Petalo; x: number; y: number; an: number } | null = null
  function bersagli() {
    if (!d) return
    camera()
    const vivi = new Set<string>(), f = d.fuoco.id, vicini = new Set(d.fuoco.vicini)
    for (const [id, e] of tutti) {
      const p = pos(id)
      if (!p || nascosta(id)) continue
      const b = corpo(id, e.f === 'luogo' ? 'luogo' : 'ent', e.nome, colFam(e.f)), q = aS(p.x, p.y); vivi.add(id)
      if (b.x === W / 2 && b.y === H / 2) { b.x = q.x; b.y = q.y }
      b.tx = q.x; b.ty = q.y
      b.rt = e.f === 'luogo' ? (id === f ? 24 : 18) : (id === f ? (vista === 'mappa' ? 30 : 38) : (vista === 'mappa' ? 18 : 25))
      b.el.classList.toggle('fuoco', id === f)
      b.el.classList.toggle('lont', !vicini.has(id))
    }
    cartinaDi = null
    for (const k in rag) if (!d.fuoco.aperti.includes(k)) delete rag[k]
    for (const k in dim) if (d.fuoco.aperti[0] !== k) delete dim[k]
    const pf = f ? pos(f) : null
    if (f && pf && corpi.get(f)) {
      const c = corpi.get(f)!, cen = { id: f, x: c.tx, y: c.ty, r: c.rt }
      const fir = [f, d.fuoco.aperti.join(','), W, H].join('|'), cc = aS(pf.x, pf.y, camT)
      if (fir !== firma) { firma = fir; ang = libero(cc, c.rt) }
      if (mx > -1e3) { const dc = Math.hypot(mx - cen.x, my - cen.y); if (dc < 200) vicino = true; else if (dc > 320) vicino = false }
      ventaglio(d.petali, cen, ang, 0, vicino || d.fuoco.aperti.length > 0, vivi)
    }
    for (const [id, b] of corpi) if (!vivi.has(id)) { b.rt = 0; b.r = 0; b.vivo = false; if (b.cx != null) { b.tx = b.x = b.cx; b.ty = b.y = b.cy! } } else b.vivo = true
  }
  function ventaglio(arr: Petalo[], centro: { id: string; x: number; y: number; r: number }, dir: number, liv: number, vic: boolean, vivi: Set<string>) {
    const aperti = d!.fuoco.aperti, ap = aperti[liv], grande = (p: Petalo) => p.id === ap && liv === aperti.length - 1
    const big0 = Math.max(80, Math.min(118, Math.min(W, H) * .19))
    // sulla Mappa i petali sono solo icone (niente testi né petali aperti): accesi se aperti
    if (vista === 'mappa' && liv > 0) return
    // le voci in riserva sono puntini (il nome compare passandoci sopra): ci sono, ma non rubano spazio
    const rs = arr.map((p) => vista === 'mappa' ? 15 : grande(p) ? (rag[p.id] || big0) : p.id === ap ? 34 : p.stato === 'riserva' ? 9 : liv ? 20 : 25)
    const d0 = centro.r + 10, ws = rs.map((r) => 2 * Math.atan((r + 6) / (d0 + r)))
    const tot = ws.reduce((a, b) => a + b, 0), max = liv ? Math.PI * 1.3 : Math.PI * 2, sc = tot > max ? max / tot : 1
    let a = 0
    const am = ws.map((w) => { const m = a + w * sc / 2; a += w * sc; return m })
    const io = arr.findIndex((p) => p.id === ap), off = dir - (io >= 0 ? am[io] : a / 2)
    arr.forEach((p, i) => {
      const r = rs[i], an = am[i] + off, b = corpoPetalo(p, centro); vivi.add(p.id)
      const dd = centro.r + r + (r > 60 ? 12 : 7)
      b.cx = centro.x; b.cy = centro.y; b.tx = centro.x + Math.cos(an) * dd; b.ty = centro.y + Math.sin(an) * dd
      b.liv = liv; b.padre = centro.id; b.colore = p.colore
      const rr = !vic && r < 60 ? 8 : r; b.rt = rr
      if (vista === 'mappa') {
        b.el.classList.add('ico'); b.el.classList.toggle('acceso', p.id === ap); b.rt = vic ? 15 : 8; b.el.classList.toggle('dot', !vic)
        if (p.id === ap) cartinaDi = { p, x: b.tx, y: b.ty, an }
        return
      }
      b.el.classList.toggle('aperta', grande(p)); b.el.classList.toggle('dot', rr < 13)
      if (p.stato === 'riserva' && b.el.title !== p.nome) b.el.title = p.nome
      b.el.classList.toggle('vicina', p.stato === 'vicina'); b.el.classList.toggle('riserva', p.stato === 'riserva')
      if (p.id === ap && p.figli.length) ventaglio(p.figli, { id: p.id, x: b.tx, y: b.ty, r }, an, liv + 1, true, vivi)
    })
  }
  const peso = (b: Corpo) => b.id === d?.fuoco.id || (b.liv != null && b.vivo) ? 0 : 1
  const eLuogo = (id: string) => tutti.get(id)?.f === 'luogo'
  function passo() {
    if (!d) return
    for (const k of ['x', 'y', 'k'] as const) cam[k] += (camT[k] - cam[k]) * .12
    bersagli()
    const L = [...corpi.values()]
    for (const b of L) {
      b.vx = (b.vx + (b.tx - b.x) * .05) * .78; b.vy = (b.vy + (b.ty - b.y) * .05) * .78; b.x += b.vx; b.y += b.vy
      // sulla Mappa i token stanno al loro posto vero: non si spostano mai per far spazio
      if (b.liv == null && (vista === 'mappa' || eLuogo(b.id))) { b.x = b.tx; b.y = b.ty }
      b.r += (b.rt - b.r) * .2
    }
    if (vista === 'glifo') for (let i = 0; i < L.length; i++) for (let j = i + 1; j < L.length; j++) {
      const a = L[i], c = L[j]
      if (a.r < 2 || c.r < 2 || a.padre === c.id || c.padre === a.id) continue
      const wa = peso(a) * (eLuogo(a.id) ? 0 : 1), wc = peso(c) * (eLuogo(c.id) ? 0 : 1)
      if (wa + wc === 0) continue
      const dx = c.x - a.x, dy = c.y - a.y, dd = Math.hypot(dx, dy) || .01, m = a.r + c.r + 6 - dd
      if (m > 0) { const s = m / (wa + wc) * .5, ux = dx / dd, uy = dy / dd; a.x -= ux * s * wa; a.y -= uy * s * wa; c.x += ux * s * wc; c.y += uy * s * wc }
    }
    for (const b of L) {
      const r = Math.max(0, b.r), lu = b.liv == null && eLuogo(b.id)
      const w = lu ? Math.max(2 * r, (b.el.querySelector('.t')!.textContent ?? '').length * 7 + 18) : 2 * r, h = lu ? Math.min(2 * r, 30) : 2 * r
      b.el.style.width = w + 'px'; b.el.style.height = h + 'px'
      b.el.style.transform = `translate(${b.x - w / 2}px,${b.y - h / 2}px)`; b.el.style.display = r < 1.5 ? 'none' : ''
    }
    // non copre mai un elemento più importante: in Mappa un'icona sopra un altro token si fa trasparente
    if (vista === 'mappa') for (const b of L) if (b.liv != null && b.vivo) {
      let sotto = false
      for (const [id, e] of tutti) { if (id === d.fuoco.id || e.f === 'luogo') continue; const t = corpi.get(id); if (t && t.r > 2 && Math.hypot(t.x - b.x, t.y - b.y) < t.r + b.r - 2) { sotto = true; break } }
      b.el.classList.toggle('sotto', sotto)
    }
    fondo(); cartina()
  }

  // sulla Mappa la foglia accesa si apre in forma contenuta: titolo, le voci che contano adesso, il contatore
  const ct = document.createElement('div'); ct.className = 'cartina'; ct.hidden = true; el.appendChild(ct)
  let ctFir = ''
  function cartina() {
    if (vista !== 'mappa' || !cartinaDi) { ct.hidden = true; ctFir = ''; return }
    const { p, x, y, an } = cartinaDi, c = p.conta
    // in Mappa le voci in riserva spariscono: restano attive e vicine, le più importanti prima
    const it = p.voci ? p.voci.filter((v) => v.stato !== 'riserva').map((v) => ({ id: v.id, n: v.nome, t: v.testo, st: v.stato as string, q: v.colore }))
      : [{ id: p.id, n: '', t: p.testo, st: '', q: undefined as string | undefined }, ...p.figli.map((f) => ({ id: f.id, n: f.nome, t: f.testo, st: '', q: undefined }))]
    const dm = dim[p.id], larga = !!dm && dm.w > 290, scelta = d!.fuoco.aperti[1]
    const fir = p.id + '|' + it.map((v) => v.id + v.st + v.t).join(',') + '|' + larga + '|' + scelta
    if (fir !== ctFir) {
      ctFir = fir
      ct.style.setProperty('--c', p.colore)
      ct.innerHTML = `<h5>${esc(p.nome.replace(/ · \d+$/, ''))}</h5><ol class="lista">${it.map((v) => `<li class="${v.st}${scelta === v.id ? ' scelta' : ''}" data-sez="${esc(v.id)}" style="${v.q ? '--q:' + v.q : ''}">${v.n ? `<b>${esc(v.n)}</b> ` : ''}<span>${esc(v.t)}</span></li>`).join('')}</ol>`
        + (c ? `<small>${it.length} utili adesso${c.riserva ? ` · ${c.riserva} in riserva (nel Glifo)` : ''}</small>` : '') + '<i class="maniglia" title="Trascina per allargare"></i>'
    }
    ct.classList.toggle('larga', larga)
    ct.style.width = (dm ? dm.w : 230) + 'px'; ct.querySelector<HTMLElement>('.lista')!.style.maxHeight = (dm ? dm.h : 104) + 'px'
    ct.hidden = false
    const w = ct.offsetWidth, h = ct.offsetHeight, dx = Math.cos(an), dy = Math.sin(an)
    let lx = x + dx * 26 + (dx < -.3 ? -w : dx > .3 ? 0 : -w / 2), ly = y + dy * 26 + (dy < -.3 ? -h : dy > .3 ? 0 : -h / 2)
    if (tiraC && ct.dataset.lx) { lx = +ct.dataset.lx; ly = +ct.dataset.ly! } // mentre la allarghi resta ferma
    lx = Math.max(6, Math.min(W - w - 6, lx)); ly = Math.max(44, Math.min(H - h - 6, ly)); ct.dataset.lx = String(lx); ct.dataset.ly = String(ly)
    ct.style.transform = `translate(${lx}px,${ly}px)`
    // se copre un token si fa velata (torna piena quando ci vai sopra)
    let vela = false
    for (const [id, e] of tutti) { if (id === d!.fuoco.id || e.f === 'luogo') continue; const t = corpi.get(id); if (t && t.r > 2 && t.x > lx - t.r && t.x < lx + w + t.r && t.y > ly - t.r && t.y < ly + h + t.r) { vela = true; break } }
    ct.classList.toggle('vela', vela)
  }
  ct.addEventListener('wheel', (e) => e.stopPropagation(), { passive: true })
  ct.addEventListener('pointermove', (e) => {
    if (!tiraC || !cartinaDi) return
    dim[cartinaDi.p.id] = { w: Math.max(200, Math.min(W - 20, tiraC.w + e.clientX - tiraC.x)), h: Math.max(80, Math.min(H - 120, tiraC.h + e.clientY - tiraC.y)) }
  })
  ct.addEventListener('pointerdown', (e) => {
    e.stopPropagation()
    if ((e.target as HTMLElement).classList.contains('maniglia') && cartinaDi) {
      e.preventDefault(); const dd = dim[cartinaDi.p.id] ?? { w: 230, h: 118 }; tiraC = { x: e.clientX, y: e.clientY, w: dd.w, h: dd.h }; ct.setPointerCapture(e.pointerId)
    }
  })
  ct.addEventListener('dblclick', (e) => {
    const li = (e.target as HTMLElement).closest<HTMLElement>('li[data-sez]')
    if (li && d?.fuoco.id) gesti.scheda(d.fuoco.id, li.dataset.sez)
  })
  ct.addEventListener('pointerup', (e) => {
    e.stopPropagation()
    if (tiraC) { tiraC = null; return }
    const li = (e.target as HTMLElement).closest<HTMLElement>('li[data-sez]')
    if (li && cartinaDi) { const v = li.dataset.sez!; if (v !== cartinaDi.p.id) gesti.apri(v, 1) }
  })

  // il Glifo mostra tutti i legami; la Mappa solo quelli sopra la soglia o scelti coi filtri
  const passa = (l: LegameBolle) => !d!.legamiSpenti.has(l.tipo) && !nascosta(l.a) && !nascosta(l.b)
    && (vista === 'glifo' || l.grado >= d!.soglia || d!.sempre.has(tutti.get(l.a)!.f) || d!.sempre.has(tutti.get(l.b)!.f))
  function fondo() {
    const f = d!.fuoco.id, fl = f ? tutti.get(f) : undefined
    let h = ''
    if (vista === 'mappa') {
      const o = aS(0, 0), z = cam.k * fit
      // forme neutre: il terreno e le aree dei luoghi (la pianta vera arriva dagli editor delle mappe)
      h += `<g transform="translate(${o.x} ${o.y}) scale(${z})"><rect x="-400" y="-300" width="1800" height="1300" class="terreno"/>`
        + [...tutti.values()].filter((l) => l.f === 'luogo' && l.dentro && l.mappa).map((l) =>
          `<rect class="area${f === l.id ? ' fuoco' : ''}" x="${l.mappa!.x * M}" y="${l.mappa!.y * M}" width="${(l.mappa!.w ?? 0) * M}" height="${(l.mappa!.h ?? 0) * M}" rx="6"/>`).join('') + '</g>'
    } else {
      const s = cam.k * fit
      h += [...tutti.values()].filter((l) => l.f === 'luogo').map((l) => {
        const c = aS(l.glifo.x, l.glifo.y), spento = !!fl && fl.f === 'luogo' && f !== l.id && l.dentro !== f && fl.dentro !== null
        return `<circle class="zona${spento ? ' dim' : ''}" style="--z:${colFam('luogo')}" cx="${c.x}" cy="${c.y}" r="${(l.glifo.r ?? 0) * s}"/>`
      }).join('')
    }
    const per = f ? d!.mondo.percorsi[f] : undefined
    if (per) {
      const pts = per.map((id) => { const l = tutti.get(id)!; return vista === 'glifo' ? aS(l.glifo.x, l.glifo.y) : aS((l.mappa!.x + (l.mappa!.w ?? 0) / 2) * M, (l.mappa!.y + (l.mappa!.h ?? 0) / 2) * M) })
      h += `<polyline points="${pts.map((p) => p.x + ',' + p.y).join(' ')}" fill="none" stroke="#a8322b" stroke-width="4" stroke-dasharray="10 8" opacity=".8"/>`
        + pts.map((p, i) => `<circle cx="${p.x}" cy="${p.y}" r="13" fill="#a8322b"/><text x="${p.x}" y="${p.y + 5}" text-anchor="middle" fill="#fff" font-weight="700" font-size="14">${i + 1}</text>`).join('')
    }
    const legami = d!.mondo.legami.filter(passa)
    // legami accesi verso chi è fuori vista: un segno sul bordo con il nome, nella direzione giusta
    if (f) for (const l of legami) {
      if (l.a !== f && l.b !== f) continue
      const o = l.a === f ? l.b : l.a, q = corpi.get(o)
      if (!q || !pos(o) || (q.x > 0 && q.x < W && q.y > 40 && q.y < H)) continue
      const x = Math.min(Math.max(q.x, 60), W - 60), y = Math.min(Math.max(q.y, 56), H - 20), n = tutti.get(o)!.nome
      h += `<g><rect x="${x - n.length * 4 - 14}" y="${y - 13}" width="${n.length * 8 + 28}" height="26" rx="13" fill="#8a2e2a"/><text x="${x}" y="${y + 5}" text-anchor="middle" fill="#fff" font-size="13" font-weight="700">${q.x < 0 ? '← ' : ''}${esc(n)}${q.x > W ? ' →' : ''}${q.y < 40 ? ' ↑' : ''}${q.y > H ? ' ↓' : ''}</text></g>`
    }
    h += legami.map((l) => {
      const p = corpi.get(l.a), q = corpi.get(l.b)
      if (!p || !q || !pos(l.a) || !pos(l.b)) return ''
      const st = f ? (l.a === f || l.b === f ? 'on' : 'off') : '', col = d!.mondo.tipiLegame.find((t) => t.id === l.tipo)?.colore ?? '#7a7f78'
      return `<path class="filo ${st}" style="--l:${col}" d="M${p.x} ${p.y}Q${(p.x + q.x) / 2} ${(p.y + q.y) / 2 - 30} ${q.x} ${q.y}"/>`
    }).join('')
    for (const b of corpi.values()) if (b.liv != null && b.vivo && b.r > 2) { const c = corpi.get(b.padre!); if (c) h += `<line class="stelo" stroke="${b.colore}" x1="${c.x}" y1="${c.y}" x2="${b.x}" y2="${b.y}"/>` }
    svg.innerHTML = h
  }

  // gesti: gli stessi in tutte le schermate
  const bordo = (b: Corpo | undefined, x: number, y: number) => !!b && b.el.classList.contains('aperta') && Math.abs(Math.hypot(x - b.x, y - b.y) - b.r) < 14
  const suMossa = (e: PointerEvent) => {
    const r = el.getBoundingClientRect(); mx = e.clientX - r.left; my = e.clientY - r.top
    if (tira) { const b = corpi.get(tira)!; rag[tira] = Math.max(80, Math.min(Math.min(W, H) * .45, Math.hypot(mx - b.cx0!, my - b.cy0!))); return }
    const t = (e.target as HTMLElement).closest?.<HTMLElement>('.pet.aperta'); el.style.cursor = t && bordo(corpi.get(t.dataset.id!), mx, my) ? 'nwse-resize' : ''
  }
  const fuori = () => { mx = my = -1e4 }
  const giuP = (e: PointerEvent) => {
    const tg = e.target as HTMLElement, tp = tg.closest<HTMLElement>('.pet.aperta'), r0 = el.getBoundingClientRect()
    if (tp) { const b = corpi.get(tp.dataset.id!)!, x = e.clientX - r0.left, y = e.clientY - r0.top; if (bordo(b, x, y)) { tira = b.id; b.cx0 = b.x; b.cy0 = b.y; el.setPointerCapture(e.pointerId); giu = null; e.preventDefault(); return } }
    if (tg.closest('.corpo')) return
    const b = tg.closest<HTMLElement>('.b'); giu = { id: b?.dataset.id }
  }
  const suP = (e: PointerEvent) => {
    if (tira) { tira = null; giu = null; return }
    if ((e.target as HTMLElement).closest('.corpo')) { giu = null; return }
    const g = giu; giu = null
    if (!g) return
    const id = g.id
    if (!id) { gesti.indietro(); return }
    if (tutti.has(id)) { gesti.metti(id); return }
    const b = corpi.get(id)
    if (!b || b.liv == null) return
    if (vista === 'mappa' && d!.fuoco.aperti[0] === id) { gesti.apri(id, 0, true); return }
    gesti.apri(id, b.liv)
  }
  const clic = (e: MouseEvent) => {
    const a = (e.target as HTMLElement).closest<HTMLElement>('[data-a=figlio]')
    if (a) gesti.aggiungi(a.closest<HTMLElement>('.b')!.dataset.id!)
  }
  // doppio clic = la versione decisa: su una bolla fuoco e scheda aperta in Bacheca, su un petalo la scheda a quella parte
  const doppio = (e: MouseEvent) => {
    const tg = e.target as HTMLElement
    if (tg.closest('.corpo') || tg.closest('.cartina')) return
    const id = tg.closest<HTMLElement>('.b')?.dataset.id
    if (!id) return
    if (tutti.has(id)) { gesti.metti(id); gesti.scheda(id); return }
    if (d?.fuoco.id) gesti.scheda(d.fuoco.id, id)
  }
  el.addEventListener('dblclick', doppio)
  el.addEventListener('pointermove', suMossa); el.addEventListener('pointerleave', fuori)
  el.addEventListener('pointerdown', giuP); el.addEventListener('pointerup', suP); el.addEventListener('click', clic)

  let giro = requestAnimationFrame(function ciclo() { passo(); giro = requestAnimationFrame(ciclo) })
  return {
    aggiorna(x: Dati) { d = x; tutti = new Map(x.mondo.bolle.map((b) => [b.id, b])) },
    chiudi() {
      cancelAnimationFrame(giro); ro.disconnect()
      el.removeEventListener('pointermove', suMossa); el.removeEventListener('pointerleave', fuori)
      el.removeEventListener('dblclick', doppio)
      el.removeEventListener('pointerdown', giuP); el.removeEventListener('pointerup', suP); el.removeEventListener('click', clic)
      svg.remove(); ct.remove(); for (const b of corpi.values()) b.el.remove()
    },
  }
}
