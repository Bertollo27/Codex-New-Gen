// Il generatore dei dungeon (regola D30): tipo → programma delle stanze → grafo dei collegamenti (rami, giri, stanze
// importanti in fondo) → forme e misure → porte, acqua, luci, crolli, trappole → arredo (pareti o centro, D15-D19).
// Seme fisso per livello: stesso seme, stesso dungeon. Le stanze e i passaggi «tuoi» restano e il resto nasce attorno.
import type { FormaStanzaD, PortaD } from '../../../../condiviso/dungeon.ts'
import type { PuntoM } from '../../../../condiviso/tipi.ts'
import { ABITATE, ASCIUTTE, FUN, H, PROFILI, QUEST, TIPI, TRAPPOLE, VOCI, W, type TipoD } from './tabelle.ts'

export interface Stanza {
  id: number; fun: string; nome?: string; x: number; y: number; w: number; h: number; forma: FormaStanzaD; sg: number
  tua?: boolean; radice?: boolean; segreta?: boolean; luce?: boolean; acqua?: boolean; crollo?: boolean; nota?: string
  richiesta?: string | null; scala?: 'su' | 'giu' | null; arredo: { k: string; x: number; y: number; r?: number }[]
}
export interface Passaggio { a: number; b: number; porta?: PortaD; tuo?: boolean; giro?: boolean; storto?: boolean; sg?: number; largo?: number; canale?: boolean }
export interface Trappola { a: number; b: number; t: number; tipo: string }
export interface Livello { nome: string; tipo: string | null; seme: number; stanze: Stanza[]; passaggi: Passaggio[]; trappole: Trappola[] }
export interface Stato { nome: string; tipo: string; profilo: string; voci: Record<string, number>; ingresso: string; quest: boolean; livelli: Livello[] }

export function rng(a: number) { return () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296 } }
const scegli = <T>(r: () => number, a: T[]) => a[Math.floor(r() * a.length)]
function pesa<K extends string>(r: () => number, o: Partial<Record<K, number>>): K {
  const voci = Object.entries(o) as [K, number][]; let x = r() * voci.reduce((t, [, v]) => t + v, 0)
  for (const [k, v] of voci) { x -= v; if (x <= 0) return k }
  return voci[0][0]
}
export const centro = (s: { x: number; y: number; w: number; h: number }) => ({ x: s.x + s.w / 2, y: s.y + s.h / 2 })
const sovrapposte = (a: { x: number; y: number; w: number; h: number }, b: { x: number; y: number; w: number; h: number }, g: number) =>
  a.x < b.x + b.w + g && b.x < a.x + a.w + g && a.y < b.y + b.h + g && b.y < a.y + a.h + g
export const tipoDi = (S: Stato, l: Livello): TipoD => TIPI[l.tipo ?? S.tipo]
export function voce(S: Stato, l: Livello, k: string): number {
  const v = VOCI.find((x) => x.k === k)!
  return S.voci[k] ?? v.da(tipoDi(S, l), PROFILI[S.profilo])
}
export const stanza = (l: Livello, id: number) => l.stanze.find((s) => s.id === id)
export const toccano = (p: Passaggio, id: number) => p.a === id || p.b === id
export const uscite = (l: Livello, id: number) => l.passaggi.filter((p) => toccano(p, id)).length

/** Il contorno delle stanze non squadrate (null per le squadrate). */
export function contorno(s: Stanza): PuntoM[] | null {
  const c = centro(s), rx = s.w / 2, ry = s.h / 2
  if (s.forma === 'tonda') return Array.from({ length: 28 }, (_, i) => { const a = i / 28 * Math.PI * 2; return [c.x + Math.cos(a) * rx, c.y + Math.sin(a) * ry] })
  if (s.forma === 'ott') { const k = Math.min(rx, ry) * .42; return [[s.x + k, s.y], [s.x + s.w - k, s.y], [s.x + s.w, s.y + k], [s.x + s.w, s.y + s.h - k], [s.x + s.w - k, s.y + s.h], [s.x + k, s.y + s.h], [s.x, s.y + s.h - k], [s.x, s.y + k]] }
  if (s.forma === 'grotta') {
    const r = rng(s.sg || 1), f = [r() * 6, r() * 6]
    return Array.from({ length: 22 }, (_, i) => {
      const a = i / 22 * Math.PI * 2, k = Math.min(1.08, .78 + .16 * Math.sin(a * 2 + f[0]) + .1 * Math.sin(a * 3 + f[1]) + .07 * (r() - .5) * 2)
      return [c.x + Math.cos(a) * rx * k, c.y + Math.sin(a) * ry * k] as PuntoM
    })
  }
  return null
}
function tocca(p: PuntoM[], s: Stanza) {
  for (let i = 0; i < p.length - 1; i++) for (let t = 0; t <= 1; t += .05) {
    const x = p[i][0] + (p[i + 1][0] - p[i][0]) * t, y = p[i][1] + (p[i + 1][1] - p[i][1]) * t
    if (x > s.x + .5 && x < s.x + s.w - .5 && y > s.y + .5 && y < s.y + s.h - .5) return true
  }
  return false
}
/** Il percorso di un passaggio: gomito a L che evita le altre stanze; nelle grotte un po' storto. */
export function percorso(l: Livello, a: Stanza, b: Stanza, g: Passaggio): PuntoM[] {
  const ca = centro(a), cb = centro(b), oriz = Math.abs(cb.x - ca.x) > Math.abs(cb.y - ca.y)
  const uno: PuntoM[] = oriz ? [[ca.x, ca.y], [cb.x, ca.y], [cb.x, cb.y]] : [[ca.x, ca.y], [ca.x, cb.y], [cb.x, cb.y]]
  const due: PuntoM[] = oriz ? [[ca.x, ca.y], [ca.x, cb.y], [cb.x, cb.y]] : [[ca.x, ca.y], [cb.x, ca.y], [cb.x, cb.y]]
  const urta = (q: PuntoM[]) => l.stanze.some((s) => s !== a && s !== b && tocca(q, s))
  let p = urta(uno) && !urta(due) ? due : uno
  if (g.storto) {
    const r = rng(g.sg ?? 3), q: PuntoM[] = [p[0]]
    for (let i = 0; i < p.length - 1; i++) {
      const [x1, y1] = p[i], [x2, y2] = p[i + 1], n = Math.max(1, Math.round(Math.hypot(x2 - x1, y2 - y1) / 2.5))
      for (let j = 1; j <= n; j++) { const t = j / n, s = j < n ? 1.2 : 0; q.push([x1 + (x2 - x1) * t + (r() - .5) * s, y1 + (y2 - y1) * t + (r() - .5) * s]) }
    }
    p = q
  }
  return p
}
/** Il primo punto del percorso fuori dalla stanza (dal fondo se `dalFondo`): lì sta la porta. */
export function uscita(p: PuntoM[], s: Stanza, dalFondo: boolean) {
  const q = dalFondo ? p.slice().reverse() : p
  for (let i = 0; i < q.length - 1; i++) {
    const [x1, y1] = q[i], [x2, y2] = q[i + 1], n = Math.ceil(Math.hypot(x2 - x1, y2 - y1) * 6)
    for (let j = 0; j <= n; j++) {
      const t = j / n, x = x1 + (x2 - x1) * t, y = y1 + (y2 - y1) * t
      if (!(x >= s.x + .15 && x <= s.x + s.w - .15 && y >= s.y + .15 && y <= s.y + s.h - .15)) return { x, y, angolo: Math.atan2(y2 - y1, x2 - x1) * 180 / Math.PI }
    }
  }
  return { x: q[0][0], y: q[0][1], angolo: 0 }
}
export function vicina(l: Livello, s: { x: number; y: number; w: number; h: number }, filtro: (o: Stanza) => boolean) {
  let meglio: Stanza | undefined, d0 = 1e9; const c = centro(s)
  for (const o of l.stanze) { if (!filtro(o)) continue; const q = centro(o), d = Math.hypot(q.x - c.x, q.y - c.y); if (d < d0) { d0 = d; meglio = o } }
  return meglio
}
export function profondita(l: Livello) {
  const pr: Record<number, number> = {}, rad = l.stanze.find((s) => s.radice); if (!rad) return pr
  pr[rad.id] = 0; const coda = [rad.id]
  while (coda.length) { const a = coda.shift()!; for (const g of l.passaggi) { const b = g.a === a ? g.b : g.b === a ? g.a : null; if (b != null && pr[b] == null) { pr[b] = pr[a] + 1; coda.push(b) } } }
  return pr
}

/** L'arredo di una stanza secondo la funzione: centro per altari e sarcofagi, pareti per casse, ossa e torce. */
export function arreda(s: Stanza) {
  const r = rng(s.sg || s.id * 13), f = FUN[s.fun], out: Stanza['arredo'] = [], m = .8, c = centro(s)
  const parete = () => { const lato = Math.floor(r() * 4), u = r(); return lato === 0 ? { x: s.x + m + u * (s.w - 2 * m), y: s.y + m } : lato === 1 ? { x: s.x + s.w - m, y: s.y + m + u * (s.h - 2 * m) } : lato === 2 ? { x: s.x + m + u * (s.w - 2 * m), y: s.y + s.h - m } : { x: s.x + m, y: s.y + m + u * (s.h - 2 * m) } }
  const angolo = () => ({ x: r() < .5 ? s.x + m : s.x + s.w - m, y: r() < .5 ? s.y + m : s.y + s.h - m })
  for (const k of f.arredo) {
    if (k === 'altare') out.push({ k, x: c.x, y: s.y + Math.min(2, s.h * .3) })
    else if (k === 'sarcofagi') { const n = Math.max(1, Math.min(6, Math.floor(s.w / 3))); for (let i = 0; i < n; i++) for (const riga of s.h > 6 ? [-1, 1] : [0]) out.push({ k, x: s.x + (i + .5) * s.w / n, y: c.y + riga * s.h * .2 }) }
    else if (k === 'colonne') { const n = Math.max(2, Math.floor(s.w / 3)); for (let i = 1; i < n; i++) for (const riga of [.28, .72]) out.push({ k, x: s.x + i * s.w / n, y: s.y + riga * s.h }) }
    else if (k === 'tesoro') out.push({ k, x: c.x + (r() - .5) * s.w * .3, y: c.y + (r() - .5) * s.h * .3 })
    else if (['fuoco', 'cerchio', 'tavolo', 'scale', 'celle', 'loculi', 'grate', 'travi'].includes(k)) out.push({ k, x: c.x, y: c.y + (k === 'cerchio' ? s.h * .12 : 0) })
    else if (k === 'ossa') for (let i = 0; i < 2 + Math.floor(r() * 3); i++) out.push({ k, ...angolo() })
    else if (k === 'giacigli') for (let i = 0; i < Math.max(2, Math.floor(s.w * s.h / 14)); i++) out.push({ k, x: s.x + 1.2 + r() * (s.w - 2.4), y: s.y + 1.2 + r() * (s.h - 2.4) })
    else if (k === 'pozza') out.push({ k, x: c.x + (r() - .5) * s.w * .3, y: c.y + (r() - .5) * s.h * .3, r: Math.min(s.w, s.h) * .22 })
    else { const n = k === 'macerie' ? 2 + Math.floor(r() * 3) : k === 'funghi' ? 3 + Math.floor(r() * 4) : 1 + Math.floor(r() * 2); for (let i = 0; i < n; i++) out.push({ k, ...parete() }) }
  }
  if (s.crollo) for (let i = 0; i < 4; i++) out.push({ k: 'macerie', ...parete() })
  if (s.luce && !f.arredo.includes('torcia')) out.push({ k: 'torcia', ...parete() })
  s.arredo = out
}

/** Genera (o rigenera tenendo il tuo) un livello. */
export function genera(S: Stato, l: Livello, tieni: boolean) {
  const iLiv = S.livelli.indexOf(l), t = tipoDi(S, l), ultimo = iLiv === S.livelli.length - 1
  const r = rng(l.seme * 7919 + Object.keys(TIPI).indexOf(l.tipo ?? S.tipo) * 31 + (iLiv + 1) * 977)
  const tue = tieni ? l.stanze.filter((s) => s.tua) : [], idTue = new Set(tue.map((s) => s.id))
  l.passaggi = tieni ? l.passaggi.filter((g) => g.tuo && idTue.has(g.a) && idTue.has(g.b)) : []
  l.stanze = tue.slice(); l.trappole = []
  let seq = Math.max(0, ...l.stanze.map((s) => s.id)) + 1
  // programma: prima le richieste della quest (solo nel livello più profondo) e la scala che scende, poi il tipo
  const prog: { fun: string; richiesta?: string; giu?: boolean }[] = []
  if (S.quest && ultimo) for (const q of QUEST.richieste) if (q.fun && !l.stanze.some((s) => s.richiesta === q.id)) prog.push({ fun: q.fun, richiesta: q.id })
  if (!ultimo && !l.stanze.some((s) => s.scala === 'giu')) prog.push({ fun: 'scale', giu: true })
  for (let k = 0; prog.length + l.stanze.length < voce(S, l, 'stanze'); k++) prog.push({ fun: t.prog[k % t.prog.length] })
  // la radice: l'ingresso o l'arrivo della scala del livello di sopra, nello stesso punto
  if (!l.stanze.some((s) => s.radice)) {
    const su = iLiv > 0 ? S.livelli[iLiv - 1].stanze.find((s) => s.scala === 'giu') : undefined
    const rad: Stanza = iLiv > 0
      ? { id: seq++, fun: 'scale', radice: true, scala: 'su', x: su?.x ?? W / 2 - 2, y: su?.y ?? H - 8, w: su?.w ?? 4, h: su?.h ?? 3, forma: 'rett', sg: 11, arredo: [] }
      : { id: seq++, fun: 'ingresso', radice: true, x: Math.round(W / 2 - 2.5), y: H - 6, w: 5, h: 4, forma: t.ingresso === 'grotta' ? 'grotta' : 'rett', sg: 7, arredo: [] }
    l.stanze.unshift(rad)
  }
  const rad = l.stanze.find((s) => s.radice)!
  prog.sort((a, b) => (FUN[a.fun].importante ? 1 : 0) - (FUN[b.fun].importante ? 1 : 0) || (a.giu ? -1 : 0))
  const prof: Record<number, number> = { [rad.id]: 0 }
  for (const s of tue) if (!s.radice && !l.passaggi.some((g) => toccano(g, s.id))) { const v = vicina(l, s, (x) => x !== s && (!idTue.has(x.id) || !!x.radice)); if (v) l.passaggi.push({ a: v.id, b: s.id }) }
  const corr = voce(S, l, 'corr') / 100
  for (const p of prog) {
    const f = FUN[p.fun], area = f.area[0] + r() * (f.area[1] - f.area[0])
    const forma: FormaStanzaD = ['scale', 'pozzo', 'nicchia', 'celle'].includes(p.fun) ? 'rett' : pesa(r, t.forme)
    const asp = 1 + r() * .5, w0 = Math.max(3, Math.round(Math.sqrt(area * asp))), h0 = Math.max(3, Math.round(area / w0))
    const [w, h] = r() < .5 ? [w0, h0] : [h0, w0]
    // il padre: le importanti in fondo a un ramo, le altre preferiscono gli snodi poco carichi (D8-D12)
    const cand = l.stanze.filter((s) => !s.segreta && uscite(l, s.id) < (f.importante ? 2 : 4) && !(FUN[s.fun].importante && s.fun !== 'mostro'))
    cand.sort((a, b) => f.importante ? (prof[b.id] ?? 0) - (prof[a.id] ?? 0) + (r() - .5) * 1.5 : (uscite(l, a.id) - uscite(l, b.id)) * .6 + (r() - .5) * 2.5)
    let posata: { pad: Stanza; x: number; y: number } | null = null
    for (const pad of cand.slice(0, 5)) {
      for (let prova = 0; prova < 60 && !posata; prova++) {
        const ang = r() * Math.PI * 2, dist = (1.5 + corr * 14) * (.6 + r() * .8) + (prova > 30 ? 3 : 0), cp = centro(pad)
        const x = Math.round(cp.x + Math.cos(ang) * (pad.w / 2 + w / 2 + dist) - w / 2), y = Math.round(cp.y + Math.sin(ang) * (pad.h / 2 + h / 2 + dist) - h / 2)
        if (x < 1 || y < 1 || x + w > W - 1 || y + h > H - 1 || l.stanze.some((o) => sovrapposte({ x, y, w, h }, o, 1.6))) continue
        posata = { pad, x, y }
      }
      if (posata) break
    }
    if (!posata) continue
    const s: Stanza = { id: seq++, fun: p.fun, x: posata.x, y: posata.y, w, h, forma, sg: Math.floor(r() * 1e6), richiesta: p.richiesta ?? null, scala: p.giu ? 'giu' : null, arredo: [] }
    l.stanze.push(s); prof[s.id] = (prof[posata.pad.id] ?? 0) + 1; l.passaggi.push({ a: posata.pad.id, b: s.id })
  }
  // giri: coppie vicine non ancora collegate (D9)
  for (let giri = voce(S, l, 'giri'), prove = 0; giri > 0 && prove < 80; prove++) {
    const a = scegli(r, l.stanze); if (FUN[a.fun].importante) continue
    const b = vicina(l, a, (x) => x !== a && !l.passaggi.some((g) => toccano(g, a.id) && toccano(g, x.id)) && !FUN[x.fun].importante && !x.segreta)
    if (!b || Math.hypot(centro(a).x - centro(b).x, centro(a).y - centro(b).y) > 22) continue
    l.passaggi.push({ a: a.id, b: b.id, giro: true }); giri--
  }
  // porte (D20-D21)
  const fp = voce(S, l, 'porte') / 100
  for (const g of l.passaggi) {
    if (g.porta && g.tuo) continue
    const b = stanza(l, g.b)
    if ((t.forme.grotta ?? 0) >= 8 && r() > fp) { g.porta = 'strozzatura'; g.storto = true; g.sg = Math.floor(r() * 1e6); continue }
    g.porta = r() < fp ? (b && FUN[b.fun].importante && r() < .5 ? 'chiusa' : t.archi && r() < .5 ? 'arco' : 'porta') : t.archi && r() < .6 ? 'arco' : 'varco'
    if (t.largo) g.largo = t.largo
    if (t.canale) g.canale = true
  }
  // porte segrete verso stanze cieche (D22), mai davanti alle richieste della quest
  let nseg = voce(S, l, 'segrete')
  const ciechi = l.stanze.filter((s) => !s.radice && uscite(l, s.id) === 1 && s.fun !== 'scale').sort((a, b) => (FUN[a.fun].importante || a.richiesta ? 1 : 0) - (FUN[b.fun].importante || b.richiesta ? 1 : 0))
  for (const s of ciechi) { if (nseg <= 0) break; if (!s.richiesta && (r() < .6 || !FUN[s.fun].importante)) { const g = l.passaggi.find((x) => toccano(x, s.id)); if (g && !g.tuo) { g.porta = 'segreta'; nseg-- } } }
  // la richiesta «uscita segreta»: una galleria sul bordo dietro una porta segreta
  if (S.quest && ultimo && !l.stanze.some((s) => s.richiesta === 'r3')) {
    const cand = l.stanze.filter((s) => !s.radice && !s.segreta).sort((a, b) => Math.min(a.x, W - a.x - a.w) - Math.min(b.x, W - b.x - b.w))
    fuori: for (const lon of cand) for (const dy of [0, -4, 4, -8, 8, -12, 12]) for (const x of lon.x < W / 2 ? [1, W - 6] : [W - 6, 1]) {
      const s: Stanza = { id: seq, fun: 'vuota', nome: 'Galleria verso il fiume', x, y: Math.max(1, Math.min(H - 5, lon.y + dy)), w: 5, h: 4, forma: 'grotta', sg: 9, richiesta: 'r3', segreta: true, arredo: [] }
      if (l.stanze.some((o) => sovrapposte(s, o, 1))) continue
      seq++; l.stanze.push(s); l.passaggi.push({ a: lon.id, b: s.id, porta: 'segreta' }); break fuori
    }
  }
  // acqua, luci, crolli, trappole (D23-D25) e arredo
  const pa = voce(S, l, 'acqua') / 100, pl = voce(S, l, 'luci') / 100, pc = voce(S, l, 'crolli') / 100
  for (const s of l.stanze) {
    if (s.tua) continue
    s.acqua = ASCIUTTE.includes(s.fun) ? false : t.canale ? ['cisterna', 'raccolta'].includes(s.fun) || r() < .3 : r() < pa * .5 || s.fun === 'cisterna'
    s.luce = ABITATE.includes(s.fun) ? r() < .5 + pl : r() < pl * .3
    s.crollo = r() < pc * .3
    arreda(s)
  }
  for (const g of l.passaggi) if (!g.tuo && g.porta !== 'segreta' && r() < pc * .12 && l.passaggi.length > l.stanze.length) g.porta = 'crollo'
  const davanti = l.passaggi.filter((g) => g.porta !== 'segreta').sort((a, b) => (FUN[stanza(l, b.b)?.fun ?? 'vuota'].importante ? 1 : 0) - (FUN[stanza(l, a.b)?.fun ?? 'vuota'].importante ? 1 : 0) + (r() - .5))
  for (const g of davanti.slice(0, voce(S, l, 'trappole'))) l.trappole.push({ a: g.a, b: g.b, t: r(), tipo: scegli(r, TRAPPOLE) })
}

/** Il dungeon d'esempio: una cripta con sotto una caverna, legata alla quest d'esempio. */
export function esempio(): Stato {
  const S: Stato = { nome: 'Cripta sotto il guado', tipo: 'cripta', profilo: 'normale', voci: {}, ingresso: 'cantina', quest: true, livelli: [{ nome: 'Livello 1', tipo: null, seme: 7, stanze: [], passaggi: [], trappole: [] }] }
  aggiungiLivello(S)
  return S
}
/** Aggiunge un livello sotto: quello di sopra prende la scala che scende, il nuovo parte da lì. */
export function aggiungiLivello(S: Stato) {
  const n = S.livelli.length + 1, grotte = (TIPI[S.tipo].forme.grotta ?? 0) >= 8
  S.livelli.push({ nome: 'Livello ' + n, tipo: !grotte && (S.tipo === 'cripta' || S.tipo === 'tempio') ? 'caverna' : null, seme: 7 + n * 13, stanze: [], passaggi: [], trappole: [] })
  if (n > 1) genera(S, S.livelli[n - 2], true)
  genera(S, S.livelli[n - 1], false)
}
