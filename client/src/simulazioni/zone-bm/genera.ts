// Il generatore del progetto delle zone: ogni zona, secondo il tipo e le sue impostazioni a matrioska, mette da sola
// strade che crescono curvando, edifici lungo le strade e natura grezza; tiene conto di acque, mura e isole delle
// quest. Le cose del master («tuo») non si toccano mai. Ripreso dalla demo approvata da Nico il 16/12/2026.
import type { OrigineBM, PuntoM } from '../../../../condiviso/tipi.ts'
import { angoli, area, centro, chiusa, curva, dentro, dist, dLinea, incrocio, lerp, limita, riquadro, rng, siToccano, allarga, lungo, lunghezza } from './geometria.ts'
import { ACQUE, FIUME, FUNZ, ISOLE, MACRO, MAESTRA, MATERIALI, SENTIERO, TIPI, TORRI } from './tabelle.ts'

export interface Zona { id: string; tipo: string; nome: string; punti: PuntoM[]; padre: string | null; seme: number; imp: Record<string, number | string>; solchi?: number }
export interface Edificio { id: string; zona: string | null; isola?: string; orig: OrigineBM; f: string; x: number; y: number; ang: number; w: number; h: number; piani: number; cantina: boolean; sott: number; tetto: string; ceto: string
  /** La pianta: condizione, seme per livello e stanze ritoccate dal master («livello|indice»). */
  cond?: string; semi?: Record<string, number>; stanze?: Record<string, { tipo?: string; nome?: string; pavimento?: string; finestre?: boolean }> }
export interface Strada { id: string; nome?: string; cp?: PuntoM[]; pts: PuntoM[]; larg: number; tipo: 'maestra' | 'via' | 'vicolo' | 'sentiero' | 'raccordo'; orig: OrigineBM; zona: string | null; isola?: string; accesso?: boolean }
export interface Acqua { id: string; nome: string; tipo: string; cp: PuntoM[]; larg: number; orig: OrigineBM }
export interface PortaMuro { x: number; y: number; tipo: string }
export interface Muro { id: string; nome: string; mat: string; cp: PuntoM[]; chiuso: boolean; torri: string; passo: number; fossato: boolean; orig: OrigineBM; zona: string | null; porte: PortaMuro[]; tipiPorte: Record<string, string> }
export interface PosaIsola { id: string; p: string; x: number; y: number; ang: number }
export interface Pianta { x: number; y: number; r: number; k: string; zona: string | null }
export interface Stato {
  zone: Zona[]; edifici: Edificio[]; strade: Strada[]; acque: Acqua[]; muri: Muro[]; isole: PosaIsola[]; alberi: Pianta[]; seq: number
  preset: { zone: { nome: string; tipo: string; imp: Record<string, number | string> }[]; edifici: { nome: string; f: string; w: number; h: number; piani: number; cantina: boolean; sott: number; tetto: string; ceto: string }[] }
}

export const nuovoId = (S: Stato, p: string) => p + (S.seq++)
export const zona = (S: Stato, id: string | null) => S.zone.find((z) => z.id === id)
export const figli = (S: Stato, id: string) => S.zone.filter((z) => z.padre === id)
export function radiceDi(S: Stato, z: Zona): Zona { while (z.padre) z = zona(S, z.padre)!; return z }
export function profondita(S: Stato, z: Zona): number { let d = 0; while (z.padre) { z = zona(S, z.padre)!; d++ } return d }
export function zonaIn(S: Stato, p: PuntoM): Zona | null {
  let best: Zona | null = null, bd = -1
  for (const z of S.zone) if (dentro(p, z.punti)) { const d = profondita(S, z); if (d > bd) { bd = d; best = z } }
  return best
}
/** Il valore di una voce della zona: suo, ereditato dalla madre dello stesso genere (abitata o natura) o del tipo. */
export function imp(S: Stato, z: Zona, k: string): { v: number | string | undefined; da: string } {
  if (z.imp[k] != null) return { v: z.imp[k], da: 'qui' }
  let p = zona(S, z.padre)
  while (p) {
    if (p.imp[k] != null && (k === 'ceto' || !!TIPI[p.tipo].ab === !!TIPI[z.tipo].ab)) return { v: p.imp[k], da: p.nome }
    p = zona(S, p.padre)
  }
  return { v: (TIPI[z.tipo] as unknown as Record<string, number | string | undefined>)[k], da: 'tipo' }
}
const num = (S: Stato, z: Zona, k: string, d = .5) => Number(imp(S, z, k).v ?? d)
export const cornE = (e: Edificio, m = 0) => angoli(e.x, e.y, e.w, e.h, e.ang, m)

// ---------- acque ----------
export const lineaAcqua = (a: Acqua) => ACQUE[a.tipo].area ? curva(chiusa(a.cp), 4) : curva(a.cp, 4)
export function sullAcqua(S: Stato, p: PuntoM, m: number, linee = S.acque.map((a) => [a, lineaAcqua(a)] as const)): boolean {
  for (const [a, pts] of linee) {
    if (ACQUE[a.tipo].area) { if (dentro(p, pts) || dLinea(p, pts)[0] < m) return true } else if (dLinea(p, pts)[0] < a.larg / 2 + m) return true
  }
  return false
}

// ---------- mura: tracciato, torri, porte, fossato ----------
export function tracciato(S: Stato, m: Muro): PuntoM[] {
  const z = m.orig === 'auto' && m.zona ? zona(S, m.zona) : null
  const cp = z ? z.punti : m.cp
  return m.chiuso ? chiusa(cp) : cp
}
export interface Opere { pts: PuntoM[]; torri: { x: number; y: number; r: number }[]; porte: { x: number; y: number; a: number; larg: number; tipo: string; strada: string | null; orig: OrigineBM }[]; fossato: PuntoM[] | null; sp: number }
/** Le strade che portano fuori (non le vie e i vicoli proposti dentro i quartieri) aprono una porta dove passano. */
const portaFuori = (s: Strada) => s.orig !== 'auto' || s.tipo === 'maestra' || s.tipo === 'sentiero' || s.tipo === 'raccordo' || !!s.accesso
export function opere(S: Stato, m: Muro): Opere {
  const pts = tracciato(S, m), M = MATERIALI[m.mat], porte: Opere['porte'] = []
  for (const s of S.strade.filter(portaFuori)) for (let i = 1; i < pts.length; i++) for (let j = 1; j < s.pts.length; j++) {
    const q = incrocio(pts[i - 1], pts[i], s.pts[j - 1], s.pts[j])
    if (!q || porte.some((p) => dist([p.x, p.y], q) < 6)) continue
    const chiave = `${s.id}`, tipo = m.tipiPorte[chiave] ?? (s.tipo === 'maestra' ? 'porta fortificata' : s.tipo === 'sentiero' ? 'postierla' : 'porta')
    porte.push({ x: q[0], y: q[1], a: Math.atan2(pts[i][1] - pts[i - 1][1], pts[i][0] - pts[i - 1][0]), larg: s.larg + 2, tipo, strada: s.id, orig: 'auto' })
  }
  for (const p of m.porte) { const [, q, k] = dLinea([p.x, p.y], pts); porte.push({ x: q[0], y: q[1], a: Math.atan2(pts[k][1] - pts[k - 1][1], pts[k][0] - pts[k - 1][0]), larg: p.tipo === 'postierla' ? 2 : 4, tipo: p.tipo, strada: null, orig: 'tuo' }) }
  const r = TORRI[m.torri] ?? 0, torri: Opere['torri'] = []
  if (r) {
    const vicinaPorta = (q: PuntoM) => porte.some((p) => dist([p.x, p.y], q) < p.larg / 2 + r + 1.5)
    const metti = (q: PuntoM) => { if (!vicinaPorta(q) && !torri.some((t) => dist([t.x, t.y], q) < r * 2.2)) torri.push({ x: q[0], y: q[1], r }) }
    for (const q of pts) metti(q)
    for (const { p } of lungo(pts, Math.max(12, m.passo), m.passo)) metti(p)
    for (const p of porte) if (p.tipo === 'porta fortificata') for (const lato of [-1, 1]) torri.push({ x: p.x + Math.cos(p.a) * lato * (p.larg / 2 + r), y: p.y + Math.sin(p.a) * lato * (p.larg / 2 + r), r })
  }
  const fossato = m.fossato && m.chiuso && pts.length > 3 ? chiusa(allarga(pts.slice(0, -1), M.spessore / 2 + r + 5)) : null
  return { pts, torri, porte, fossato, sp: M.spessore }
}

// ---------- stato iniziale: la macrozona dall'Atlante e qualche zona d'esempio ----------
export function inizio(): Stato {
  const S: Stato = { zone: [], edifici: [], strade: [], acque: [], muri: [], isole: [], alberi: [], seq: 1, preset: { zone: [{ nome: 'Quartiere degli artigiani fitto', tipo: 'artigiani', imp: { dens: 1, curve: .6, vicoli: .8 } }, { nome: 'Bosco con radure', tipo: 'bosco', imp: { dens: .5 } }], edifici: [{ nome: 'Locanda a corte', f: 'locanda', w: 15, h: 12, piani: 2, cantina: true, sott: 0, tetto: 'coppi', ceto: 'medio' }, { nome: 'Casa-torre con sotterraneo', f: 'casa ricca', w: 9, h: 9, piani: 3, cantina: true, sott: 1, tetto: 'ardesia', ceto: 'ricco' }] } }
  S.acque.push({ id: 'a-fiume', nome: 'Fiume del Guado', tipo: 'fiume', cp: FIUME, larg: 16, orig: 'atlante' })
  S.strade.push({ id: 's-maestra', nome: 'Strada maestra', pts: curva(MAESTRA), larg: 8, tipo: 'maestra', orig: 'atlante', zona: null })
  S.strade.push({ id: 's-sentiero', nome: 'Sentiero dei boscaioli', pts: curva(SENTIERO), larg: 3, tipo: 'sentiero', orig: 'atlante', zona: null })
  const z = (tipo: string, nome: string, punti: PuntoM[], padre: string | null = null) => { const o: Zona = { id: nuovoId(S, 'z'), tipo, nome, punti, padre, seme: S.seq * 7919, imp: {} }; S.zone.push(o); return o }
  const c = z('citta', 'Borgo del Guado', [[105, 118], [178, 98], [248, 96], [272, 150], [266, 232], [226, 286], [150, 290], [96, 232]])
  z('alto', 'Quartiere alto', [[178, 106], [242, 104], [258, 148], [222, 166], [184, 152]], c.id)
  z('artigiani', 'Via dei fabbri', [[110, 212], [170, 214], [200, 252], [150, 282], [104, 236]], c.id)
  const b = z('bosco', 'Bosco del Guado', [[322, 16], [470, 26], [474, 118], [420, 124], [366, 128], [330, 96]])
  z('radura', 'Radura del cervo', [[410, 50], [446, 56], [440, 86], [408, 84]], b.id)
  const k = z('campi', 'Campi di sotto', [[316, 214], [452, 196], [466, 322], [330, 326]])
  z('fattoria', 'Fattoria Merli', [[380, 240], [430, 236], [434, 280], [384, 284]], k.id)
  z('palude', 'Le Morte', [[30, 24], [120, 20], [140, 70], [80, 96], [26, 72]])
  S.muri.push({ id: nuovoId(S, 'm'), nome: 'Mura del Borgo', mat: 'pietra', cp: [], chiuso: true, torri: 'tonde', passo: 40, fossato: false, orig: 'auto', zona: c.id, porte: [], tipiPorte: {} })
  naturaGrezza(S); rigeneraTutto(S)
  return S
}

// ---------- generazione ----------
export function rigeneraTutto(S: Stato) { raccordi(S); for (const z of S.zone.filter((z) => !z.padre)) genAlbero(S, z); puliziaNatura(S) }
function genAlbero(S: Stato, z: Zona) { genZona(S, z); for (const f of figli(S, z.id)) genAlbero(S, f) }
export function rigeneraAttorno(S: Stato, z: Zona) { raccordi(S); genAlbero(S, radiceDi(S, z)); puliziaNatura(S) }
function vicinoStrada(S: Stato, p: PuntoM, m: number) { return S.strade.some((s) => dLinea(p, s.pts)[0] < s.larg / 2 + m) }
const footIsole = (S: Stato, m = 1.5) => S.isole.map((i) => { const P = ISOLE.find((p) => p.id === i.p)!; return angoli(i.x, i.y, P.w, P.h, i.ang, m) })
/** Le linee delle mura e dei fossati, con il margine che gli altri devono tenere. */
function ostacoliMura(S: Stato) {
  return S.muri.flatMap((m) => { const o = opere(S, m), r = TORRI[m.torri] ?? 0; return [{ pts: o.pts, m: o.sp / 2 + r }, ...(o.fossato ? [{ pts: o.fossato, m: 3 }] : [])] })
}
const sulleMura = (mura: { pts: PuntoM[]; m: number }[], p: PuntoM, extra: number) => mura.some((o) => dLinea(p, o.pts)[0] < o.m + extra)

function raccordi(S: Stato) {
  S.strade = S.strade.filter((s) => !s.isola)
  for (const is of S.isole) {
    const P = ISOLE.find((p) => p.id === is.p)!, c = Math.cos(is.ang), s = Math.sin(is.ang)
    P.inn.forEach(([dx, dy], n) => {
      const st: PuntoM = [is.x + dx * c - dy * s, is.y + dx * s + dy * c]
      const [ux, uy] = Math.abs(dx) / P.w > Math.abs(dy) / P.h ? [Math.sign(dx), 0] : [0, Math.sign(dy)]
      const dir: PuntoM = [ux * c - uy * s, ux * s + uy * c], p1: PuntoM = [st[0] + dir[0] * 6, st[1] + dir[1] * 6]
      let best: PuntoM | null = null, bd = 1e9
      for (const r of S.strade) { if (r.isola === is.id) continue; const [d, q] = dLinea(p1, r.pts); if (d < bd) { bd = d; best = q } }
      if (!best) return
      const ctrl: PuntoM = [p1[0] + dir[0] * bd * .45, p1[1] + dir[1] * bd * .45], pts: PuntoM[] = [st]
      for (let t = 0; t <= 1.0001; t += 1 / Math.max(6, Math.ceil(bd / 4))) { const a = (1 - t) * (1 - t), b = 2 * (1 - t) * t, d = t * t; pts.push([a * p1[0] + b * ctrl[0] + d * best[0], a * p1[1] + b * ctrl[1] + d * best[1]]) }
      S.strade.push({ id: `r-${is.id}-${n}`, nome: 'Raccordo di ' + P.nome, pts, larg: 4, tipo: 'raccordo', orig: 'auto', isola: is.id, zona: zonaIn(S, st)?.id ?? null })
    })
  }
}

function cresci(S: Stato, z: Zona, R: () => number, start: PuntoM, ang: number, lung: number, curve: number, escl: Set<string>, ost: Ostacoli): PuntoM[] | null {
  const pts = [start]; let a = ang, p = start; const ph = R() * 6.28
  for (let i = 1; i * 5 < lung; i++) {
    a += Math.sin(i * .45 + ph) * curve * .22 + (R() - .5) * curve * .18
    const q: PuntoM = [p[0] + Math.cos(a) * 5, p[1] + Math.sin(a) * 5]
    if (!dentro(q, z.punti) || sullAcqua(S, q, 1, ost.acque) || sulleMura(ost.mura, q, 1.5)) { if (i < 3) return null; break }
    if (i > 2) { let hit: PuntoM | null = null; for (const s of S.strade) { if (escl.has(s.id)) continue; const [d, c] = dLinea(q, s.pts); if (d < s.larg / 2 + 3) { hit = c; break } } if (hit) { pts.push(hit); return pts } }
    pts.push(q); p = q
  }
  return pts.length > 3 ? pts : null
}
interface Ostacoli { acque: (readonly [import('./genera.ts').Acqua, PuntoM[]])[]; mura: { pts: PuntoM[]; m: number }[] }

export function genZona(S: Stato, z: Zona) {
  const T = TIPI[z.tipo], R = rng(z.seme)
  const ost: Ostacoli = { acque: S.acque.map((a) => [a, lineaAcqua(a)] as const), mura: ostacoliMura(S) }
  S.edifici = S.edifici.filter((e) => !(e.zona === z.id && e.orig === 'auto'))
  S.strade = S.strade.filter((s) => !(s.zona === z.id && s.orig === 'auto' && !s.isola))
  S.alberi = S.alberi.filter((a) => a.zona !== z.id)
  const dens = num(S, z, 'dens'), curve = num(S, z, 'curve'), vic = num(S, z, 'vicoli')
  const sub = figli(S, z.id).map((f) => f.punti), fi = footIsole(S)
  const libero = (p: PuntoM) => dentro(p, z.punti) && !sub.some((q) => dentro(p, q)) && !fi.some((q) => dentro(p, q))
  const inZ = (s: Strada) => s.pts.some((p) => dentro(p, z.punti))
  if (T.ab) {
    // accesso: una zona abitata senza strade vicine ne apre una verso la strada più vicina
    const c0 = centro(z.punti)
    if (!S.strade.some(inZ) || Math.min(...S.strade.map((s) => dLinea(c0, s.pts)[0])) > Math.sqrt(area(z.punti)) / 3) {
      let best: PuntoM | null = null, bd = 1e9
      for (const s of S.strade) { const [d, q] = dLinea(c0, s.pts); if (d < bd) { bd = d; best = q } }
      if (best) { const m: PuntoM = [(c0[0] + best[0]) / 2 + (R() - .5) * bd * .3, (c0[1] + best[1]) / 2 + (R() - .5) * bd * .3]; S.strade.push({ id: nuovoId(S, 's'), pts: curva([c0, m, best], 3), larg: T.accesso ? 3 : 5, tipo: T.accesso ?? 'via', orig: 'auto', zona: z.id, accesso: true }) }
    }
    if (!T.piazza) {
      // vie: crescono dalle strade che attraversano la zona; poi i vicoli dalle vie nuove
      const base = S.strade.filter(inZ), passo = lerp(60, 22, dens), nuove: Strada[] = []
      for (const s of base) {
        let acc = 0
        for (let i = 1; i < s.pts.length; i++) {
          acc += dist(s.pts[i], s.pts[i - 1]); if (acc < passo) continue
          acc = -R() * passo * .4; const p = s.pts[i]; if (!libero(p)) continue
          const t = Math.atan2(s.pts[i][1] - s.pts[i - 1][1], s.pts[i][0] - s.pts[i - 1][0])
          for (const lato of [-1, 1]) {
            if (R() < .2) continue
            const st: PuntoM = [p[0] - Math.sin(t) * lato * (s.larg / 2), p[1] + Math.cos(t) * lato * (s.larg / 2)]
            const g = cresci(S, z, R, st, t + lato * Math.PI / 2 + (R() - .5) * .5 * curve, lerp(40, 110, R()), curve, new Set([s.id]), ost)
            if (g) { const o: Strada = { id: nuovoId(S, 's'), pts: g, larg: 5, tipo: 'via', orig: 'auto', zona: z.id }; S.strade.push(o); nuove.push(o) }
          }
        }
      }
      for (const s of nuove) for (let i = 6; i < s.pts.length - 3; i += Math.max(4, Math.round(lerp(14, 5, vic)))) {
        if (R() > vic) continue; const p = s.pts[i]; if (!libero(p)) continue
        const t = Math.atan2(s.pts[i][1] - s.pts[i - 1][1], s.pts[i][0] - s.pts[i - 1][0]), lato = R() < .5 ? -1 : 1
        const g = cresci(S, z, R, p, t + lato * Math.PI / 2, lerp(18, 45, R()), Math.min(1, curve + .2), new Set([s.id]), ost)
        if (g) S.strade.push({ id: nuovoId(S, 's'), pts: g, larg: 3, tipo: 'vicolo', orig: 'auto', zona: z.id })
      }
    }
    // edifici lungo le strade
    const fl = Object.entries(T.f ?? { casa: 1 }), tot = fl.reduce((a, b) => a + b[1], 0)
    const pick = () => { let r = R() * tot; for (const [k, v] of fl) { r -= v; if (r <= 0) return k } return fl[0][0] }
    const ceto = String(imp(S, z, 'ceto').v ?? 'medio'), alt = num(S, z, 'altezza'), cs = ceto === 'ricco' ? 1.15 : ceto === 'povero' ? .88 : 1
    const prova = (e: Edificio) => {
      if (!cornE(e, .6).every(libero)) return false
      for (const q of [...cornE(e), [e.x, e.y] as PuntoM]) { if (sullAcqua(S, q, 1.5, ost.acque) || vicinoStrada(S, q, .5) || sulleMura(ost.mura, q, 1.2)) return false }
      const C2 = cornE(e, .4); return !S.edifici.some((o) => siToccano(C2, cornE(o, .4)))
    }
    const nuovo = (f: string, x: number, y: number, a: number, w: number, h: number): Edificio => {
      const F = FUNZ[f], [p0, p1] = T.piani ?? [1, 1]
      const piani = f === 'bancarella' ? 1 : Math.round(lerp(p0, p1, limita(alt + (R() - .5) * .6, 0, 1)))
      return { id: nuovoId(S, 'e'), zona: z.id, orig: 'auto', f, x, y, ang: a, w, h, piani, cantina: f !== 'bancarella' && R() < (ceto === 'ricco' ? .7 : ceto === 'povero' ? .12 : .4), sott: f === 'tempio' ? 1 : 0, tetto: F.tetto, ceto }
    }
    if (T.piazza) {
      const [x0, y0, x1, y1] = riquadro(z.punti), c = centro(z.punti)
      S.alberi.push({ x: c[0], y: c[1], r: 2, k: 'pozzo', zona: z.id })
      for (let x = x0 + 3; x < x1; x += 6.5) for (let y = y0 + 3; y < y1; y += 5.5) {
        if (R() > dens) continue; const px = x + (R() - .5) * 2, py = y + (R() - .5) * 2
        if (Math.hypot(px - c[0], py - c[1]) < 6) continue
        const e = nuovo('bancarella', px, py, (R() - .5) * .5, lerp(3, 4, R()), 2.2); if (prova(e)) S.edifici.push(e)
      }
    } else {
      const gap = lerp(5, .6, dens), fill = lerp(.5, .97, dens)
      for (const s of S.strade.filter(inZ)) {
        const c = [0]; for (let i = 1; i < s.pts.length; i++) c.push(c[i - 1] + dist(s.pts[i], s.pts[i - 1])); const Lt = c[c.length - 1]
        const a = (d: number): [PuntoM, number] => { let i = 1; while (i < c.length - 1 && c[i] < d) i++; const u = (d - c[i - 1]) / ((c[i] - c[i - 1]) || 1), A = s.pts[i - 1], B = s.pts[i]; return [[lerp(A[0], B[0], u), lerp(A[1], B[1], u)], Math.atan2(B[1] - A[1], B[0] - A[0])] }
        for (const lato of [-1, 1]) {
          let d = R() * 4
          while (d < Lt) {
            const f = pick(), F = FUNZ[f], w = lerp(F.w[0], F.w[1], R()) * cs, h = lerp(F.h[0], F.h[1], R()) * cs
            if (d + w > Lt) break
            const [q, t] = a(d + w / 2), off = s.larg / 2 + 1.2 + h / 2, nx = -Math.sin(t) * lato, ny = Math.cos(t) * lato
            const e = nuovo(f, q[0] + nx * off, q[1] + ny * off, t + (lato < 0 ? Math.PI : 0), w, h)
            if (R() < fill && prova(e)) { S.edifici.push(e); d += w + gap * (.5 + R()) } else d += 2.5
          }
        }
      }
    }
    if (T.giardini) for (let n = 0; n < area(z.punti) / 260; n++) {
      const [x0, y0, x1, y1] = riquadro(z.punti), p: PuntoM = [lerp(x0, x1, R()), lerp(y0, y1, R())]
      if (libero(p) && !vicinoStrada(S, p, 2) && !S.edifici.some((e) => dentro(p, cornE(e, 1)))) S.alberi.push({ x: p[0], y: p[1], r: lerp(2, 3.4, R()), k: 'albero', zona: z.id })
    }
  }
  if (T.f?.cappella) {
    const c = centro(z.punti), e: Edificio = { id: nuovoId(S, 'e'), zona: z.id, orig: 'auto', f: 'cappella', x: c[0], y: c[1], ang: 0, w: 7, h: 9, piani: 1, cantina: false, sott: 1, tetto: 'ardesia', ceto: 'medio' }
    if (!S.edifici.some((o) => siToccano(cornE(e, 1), cornE(o, 1)))) S.edifici.push(e)
  }
  // natura grezza della zona
  const [x0, y0, x1, y1] = riquadro(z.punti), A = area(z.punti)
  const ok = (p: PuntoM) => libero(p) && !sullAcqua(S, p, 1, ost.acque) && !vicinoStrada(S, p, 1.2) && !sulleMura(ost.mura, p, 1) && !S.edifici.some((e) => dentro(p, cornE(e, 1)))
  const caso = (): PuntoM => [lerp(x0, x1, R()), lerp(y0, y1, R())]
  if (T.nat === 'albero') {
    const n = A * dens / 38, m = lerp(6, 3.6, dens), L: PuntoM[] = []
    for (let t = 0; t < n * 5 && L.length < n; t++) { const p = caso(); if (!ok(p) || L.some((q) => dist(q, p) < m)) continue; L.push(p) }
    for (const p of L) S.alberi.push({ x: p[0], y: p[1], r: lerp(2.4, 4.4, R()), k: R() < .18 ? 'cespuglio' : 'albero', zona: z.id })
  }
  if (T.nat === 'canne') for (let t = 0; t < A * dens / 16; t++) { const p = caso(); if (ok(p)) S.alberi.push({ x: p[0], y: p[1], r: lerp(.8, 1.6, R()), k: R() < .15 ? 'pozza' : 'canna', zona: z.id }) }
  if (T.nat === 'tombe') for (let x = x0 + 2; x < x1; x += 3.2) for (let y = y0 + 2; y < y1; y += 4) { const p: PuntoM = [x + (R() - .5) * .6, y]; if (R() < dens && ok(p)) S.alberi.push({ x: p[0], y: p[1], r: .8, k: 'tomba', zona: z.id }) }
  if (T.nat === 'filari') for (let y = y0 + 3; y < y1; y += lerp(9, 6, dens)) for (let x = x0 + 3; x < x1; x += 5) { const p: PuntoM = [x, y + (R() - .5)]; if (ok(p)) S.alberi.push({ x: p[0], y: p[1], r: 1.9, k: 'frutto', zona: z.id }) }
  if (T.nat === 'campi') z.solchi = Math.round(R() * 180)
}

/** Cespugli e alberi sparsi fuori dalle zone. */
export function naturaGrezza(S: Stato) {
  const R = rng(777), ost = S.acque.map((a) => [a, lineaAcqua(a)] as const)
  S.alberi = S.alberi.filter((a) => a.zona)
  for (let t = 0; t < 420; t++) {
    const p: PuntoM = [R() * MACRO.larghezza, R() * MACRO.altezza]
    if (S.zone.some((z) => dentro(p, z.punti)) || sullAcqua(S, p, 2, ost) || vicinoStrada(S, p, 1.5)) continue
    S.alberi.push({ x: p[0], y: p[1], r: R() < .6 ? lerp(1, 1.8, R()) : lerp(2.5, 4, R()), k: R() < .6 ? 'cespuglio' : 'albero', zona: null })
  }
}
function puliziaNatura(S: Stato) {
  const ost = S.acque.map((a) => [a, lineaAcqua(a)] as const), mura = ostacoliMura(S), fi = footIsole(S, 0)
  S.alberi = S.alberi.filter((a) => {
    const p: PuntoM = [a.x, a.y]
    if (a.zona) return !sulleMura(mura, p, .5)
    return !(S.zone.some((z) => dentro(p, z.punti)) || sullAcqua(S, p, 1.5, ost) || vicinoStrada(S, p, 1.5) || sulleMura(mura, p, 1) || S.edifici.some((e) => dentro(p, cornE(e, .5))) || fi.some((q) => dentro(p, q)))
  })
}

// ---------- isole ----------
export function edificiIsola(S: Stato, is: PosaIsola) {
  const P = ISOLE.find((p) => p.id === is.p)!, c = Math.cos(is.ang), s = Math.sin(is.ang)
  S.edifici = S.edifici.filter((e) => e.isola !== is.id)
  P.ed.forEach((d, n) => S.edifici.push({ id: `ei-${is.id}-${n}`, isola: is.id, orig: 'isola', f: d.f, x: is.x + d.dx * c - d.dy * s, y: is.y + d.dx * s + d.dy * c, ang: is.ang, w: d.w, h: d.h, piani: d.piani, cantina: !!d.cantina, sott: d.sott ?? 0, tetto: FUNZ[d.f].tetto, ceto: 'medio', zona: null }))
}
export function sgomberaIsola(S: Stato, is: PosaIsola) {
  const P = ISOLE.find((p) => p.id === is.p)!, C = angoli(is.x, is.y, P.w, P.h, is.ang, .5)
  S.edifici = S.edifici.filter((e) => e.orig !== 'auto' || !siToccano(C, cornE(e)))
}
export { lunghezza }
