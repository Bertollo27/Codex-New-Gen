// L'arredo automatico del Luogo: ogni stanza si arreda da sola con la ricetta del suo tipo, quanti pezzi secondo il
// profilo (0 Spoglio, 1 Comune, 2 Ricco). Seme fisso per stanza: lo stesso disegno dà lo stesso arredo. Le stanze con
// «Fissa l'arredo» e i pezzi toccati dal master non si rifanno. Lascia liberi porte e passaggi.
import type { ElementoLuogo } from '../../../../condiviso/luogo.ts'
import { PEZZI, box, dentro, type Stato } from './pianta.ts'

type Voce = { t: string; d: 'centro' | 'muro' | 'angolo' | 'mucchio'; n: [number, number, number]; sedie?: boolean; luce?: number }
export const RICETTE: Record<string, Voce[]> = {
  'sala comune': [{ t: 'tavolo', d: 'centro', n: [1, 2, 4], sedie: true }, { t: 'camino', d: 'muro', n: [1, 1, 1], luce: 4 }, { t: 'panca', d: 'muro', n: [0, 1, 2] }],
  cucina: [{ t: 'focolare', d: 'muro', n: [1, 1, 1], luce: 3 }, { t: 'tavolo', d: 'centro', n: [1, 1, 1] }, { t: 'botte', d: 'angolo', n: [1, 2, 3] }, { t: 'scaffale', d: 'muro', n: [0, 1, 1] }],
  dispensa: [{ t: 'botte', d: 'mucchio', n: [2, 4, 6] }, { t: 'cassa', d: 'mucchio', n: [1, 3, 4] }, { t: 'scaffale', d: 'muro', n: [0, 1, 2] }],
  camera: [{ t: 'letto', d: 'muro', n: [1, 1, 2] }, { t: 'baule', d: 'muro', n: [1, 1, 1] }, { t: 'sgabello', d: 'centro', n: [0, 1, 1] }],
  stalla: [{ t: 'mangiatoia', d: 'muro', n: [1, 2, 2] }, { t: 'paglia', d: 'angolo', n: [1, 2, 3] }],
  cantina: [{ t: 'botte', d: 'mucchio', n: [2, 4, 7] }, { t: 'cassa', d: 'mucchio', n: [1, 2, 3] }],
  bottega: [{ t: 'bancone', d: 'centro', n: [1, 1, 1] }, { t: 'scaffale', d: 'muro', n: [1, 2, 3] }],
  cappella: [{ t: 'altare', d: 'muro', n: [1, 1, 1] }, { t: 'panca', d: 'centro', n: [1, 2, 4] }],
  ingresso: [], corridoio: [],
}

function seme(s: string) {
  let h = 2166136261
  for (const c of s) h = Math.imul(h ^ c.charCodeAt(0), 16777619)
  return () => { h = Math.imul(h ^ (h >>> 15), 2246822507); h = Math.imul(h ^ (h >>> 13), 3266489909); return ((h ^= h >>> 16) >>> 0) / 4294967296 }
}
type Rett = [number, number, number, number]
const rettDi = (x: number, y: number, w: number, h: number): Rett => [x - w / 2, y - h / 2, x + w / 2, y + h / 2]
const sovrap = (a: Rett, b: Rett, m = 0) => a[0] < b[2] + m && a[2] > b[0] - m && a[1] < b[3] + m && a[3] > b[1] - m

/** Rifà l'arredo proposto di tutte le stanze non fissate. */
export function arreda(S: Stato) {
  S.elementi = S.elementi.filter((e) => !(e.auto && e.origine === 'arredo'))
  for (const s of S.elementi.filter((e) => e.cosa === 'stanza' && !e.fissa)) {
    const ricetta = RICETTE[s.tipo ?? ''] ?? []
    if (!ricetta.length || !s.punti) continue
    const rnd = seme(s.id + JSON.stringify(s.punti) + s.tipo), qui = S.elementi.filter((e) => e.piano === s.piano)
    const occupati: Rett[] = qui.filter((e) => e.cosa === 'oggetto').map(box)
    const porte = qui.filter((e) => e.cosa === 'porta' && e.tipo !== 'finestra'), passaggi = qui.filter((e) => e.cosa === 'passaggio')
    const b = box(s)
    const libero = (r: Rett) => {
      const c: [number, number][] = [[r[0] + .05, r[1] + .05], [r[2] - .05, r[1] + .05], [r[2] - .05, r[3] - .05], [r[0] + .05, r[3] - .05]]
      return c.every((p) => dentro(p, s.punti!)) && !occupati.some((o) => sovrap(o, r, .1))
        && !porte.some((p) => sovrap(rettDi(p.x!, p.y!, 2.2, 2.2), r)) && !passaggi.some((p) => sovrap(rettDi(p.x!, p.y!, 2, 3), r))
    }
    for (const v of ricetta) {
      const n = v.n[S.arredo] ?? 1, [W, H, tondo] = PEZZI[v.t]
      let messi = 0, cand: [number, number, number][] = []
      if (v.d === 'muro' || v.d === 'mucchio') {
        for (let x = b[0] + W / 2; x <= b[2] - W / 2; x += .5) cand.push([x, b[1] + H / 2 + .15, 0], [x, b[3] - H / 2 - .15, 180])
        for (let y = b[1] + W / 2; y <= b[3] - W / 2; y += .5) cand.push([b[0] + H / 2 + .15, y, 90], [b[2] - H / 2 - .15, y, 270])
      }
      if (v.d === 'angolo') cand = [[b[0] + W / 2 + .15, b[1] + H / 2 + .15, 0], [b[2] - W / 2 - .15, b[1] + H / 2 + .15, 0], [b[0] + W / 2 + .15, b[3] - H / 2 - .15, 0], [b[2] - W / 2 - .15, b[3] - H / 2 - .15, 0]]
      if (v.d === 'centro') for (let x = b[0] + 1.5; x <= b[2] - 1.5; x += .5) for (let y = b[1] + 1.5; y <= b[3] - 1.5; y += .5) cand.push([x, y, 0])
      if (v.d === 'mucchio') {
        const base = cand[Math.floor(rnd() * cand.length)] ?? [0, 0, 0]
        cand.sort((p, q) => Number(p[2] !== base[2]) - Number(q[2] !== base[2]) || Math.hypot(p[0] - base[0], p[1] - base[1]) - Math.hypot(q[0] - base[0], q[1] - base[1]))
      } else for (let i = cand.length - 1; i > 0; i--) { const j = Math.floor(rnd() * (i + 1)); [cand[i], cand[j]] = [cand[j], cand[i]] }
      for (const [x, y, rot] of cand) {
        if (messi >= n) break
        const r = rot % 180 ? rettDi(x, y, H, W) : rettDi(x, y, W, H)
        if (!libero(r)) continue
        const o: ElementoLuogo = { id: `a-${s.id}-${v.t}${messi}`, cosa: 'oggetto', piano: s.piano, x, y, w: W, h: H, rot, tipo: v.t, grado: 'fuso', auto: true, origine: 'arredo', stanza: s.id, tondo: !!tondo }
        S.elementi.push(o); occupati.push(r); messi++
        if (v.luce) S.elementi.push({ id: o.id + '-luce', cosa: 'luce', piano: s.piano, x, y, tipo: 'camino', raggio: v.luce, auto: true, origine: 'arredo', stanza: s.id })
        if (v.sedie) for (const dy of [-1, 1]) for (const dx of [-.5, .5]) {
          const sx = x + dx, sy = y + dy * .85, sr = rettDi(sx, sy, .5, .5)
          if (libero(sr)) { S.elementi.push({ id: `${o.id}-s${dx}${dy}`, cosa: 'oggetto', piano: s.piano, x: sx, y: sy, w: .5, h: .5, rot: 0, tipo: 'sedia', grado: 'fuso', auto: true, origine: 'arredo', stanza: s.id, tondo: true }); occupati.push(sr) }
        }
      }
    }
  }
}
