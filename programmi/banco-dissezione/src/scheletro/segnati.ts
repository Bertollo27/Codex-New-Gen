// «✋ SEGNA A MANO» (cantiere: Nico 20/12 13:47, nella vista 21/12 01:14): per gli umanoidi che il riconoscitore delle
// foto non vede. Nico clicca pochi punti sul modello, dalla vista di sempre; ogni clic è già un punto 3D (al centro del
// volume lungo il raggio, lo trova la pagina). Qui (funzioni pure, anche per la pagina): l'ordine dei punti e la bambola a
// riposo portata sui clic (giro attorno all'alto, scala, spostamento) che stima i punti mancanti. Il salvataggio sta in
// salva-segnato.ts (solo Node).
import type { PuntoScheletro, Xyz } from './forme.ts'

/** Prima i punti che reggono lo scheletro (i primi tre si devono segnare), poi quelli che rifiniscono. */
export const SEGNA_PRIMA = ['cima', 'anca_S', 'anca_D', 'polso_S', 'polso_D', 'caviglia_S', 'caviglia_D']
export const SEGNA_POI = ['spalla_S', 'spalla_D', 'gomito_S', 'gomito_D', 'ginocchio_S', 'ginocchio_D', 'punta_S', 'punta_D', 'naso']
export const OBBLIGATI = SEGNA_PRIMA.slice(0, 3)
export const TUTTI = [...SEGNA_PRIMA, ...SEGNA_POI]

/** Il prossimo punto da segnare (o null). */
export const prossimo = (fatti: Record<string, unknown>, saltati: Set<string>) => TUTTI.find((k) => !(k in fatti) && !saltati.has(k)) ?? null

export type PuntoSegnato = PuntoScheletro
/** Lo scheletro stimato dai clic: i punti, quelli stimati (che la pagina riporta al centro del volume) e la scala della bambola. */
export interface Stima { punti: Record<string, PuntoSegnato>; stimati: string[]; scala: number }

const sub = (a: Xyz, b: Xyz): Xyz => [a[0] - b[0], a[1] - b[1], a[2] - b[2]]
const add = (a: Xyz, b: Xyz): Xyz => [a[0] + b[0], a[1] + b[1], a[2] + b[2]]
const per = (a: Xyz, s: number): Xyz => [a[0] * s, a[1] * s, a[2] * s]
const dist = (a: Xyz, b: Xyz) => Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2])
const giraY = (a: Xyz, t: number): Xyz => [a[0] * Math.cos(t) + a[2] * Math.sin(t), a[1], -a[0] * Math.sin(t) + a[2] * Math.cos(t)]
export const quattro = (v: Xyz) => v.map((x) => +x.toFixed(4)) as Xyz

/**
 * La bambola a riposo (riposo, o null se il modello non ne ha una) portata sui punti segnati: giro attorno all'alto e scala
 * ai minimi quadrati, centro sul centro dei clic. Gomito e ginocchio, se mancano, a metà fra i loro vicini segnati.
 */
export function stimaDaiSegnati (fatti: Record<string, Xyz>, riposo: Record<string, Xyz> | null): Stima {
  const punti: Record<string, PuntoSegnato> = {}
  for (const [k, X] of Object.entries(fatti)) punti[k] = { xyz: quattro(X), viste: [], scarto_cm: 0, segnato: true }
  const K = riposo ? Object.keys(fatti).filter((k) => riposo[k]) : []
  if (!riposo || K.length < 3) return { punti, stimati: [], scala: 1 }
  const media = (l: Xyz[]) => per(l.reduce(add, [0, 0, 0]), 1 / l.length)
  const cA = media(K.map((k) => riposo[k])), cB = media(K.map((k) => fatti[k]))
  let sn = 0, cs = 0
  for (const k of K) { const a = sub(riposo[k], cA), b = sub(fatti[k], cB); sn += a[2] * b[0] - a[0] * b[2]; cs += a[0] * b[0] + a[2] * b[2] }
  const prova = (t: number) => {
    let n = 0, d = 0; for (const k of K) { const a = giraY(sub(riposo[k], cA), t), b = sub(fatti[k], cB); n += a[0] * b[0] + a[1] * b[1] + a[2] * b[2]; d += a[0] ** 2 + a[1] ** 2 + a[2] ** 2 }
    const s = n / (d || 1), e = K.reduce((x, k) => x + dist(add(per(giraY(sub(riposo[k], cA), t), s), cB), fatti[k]), 0)
    return { t, s, e }
  }
  const p1 = prova(Math.atan2(sn, cs)), p2 = prova(-Math.atan2(sn, cs)), T = p1.e <= p2.e ? p1 : p2
  const daBambola = (k: string) => add(per(giraY(sub(riposo[k], cA), T.t), T.s), cB)
  const stimati: string[] = []
  const metti = (k: string, X: Xyz) => { punti[k] = { xyz: quattro(X), viste: [], scarto_cm: 0, stimato: 'dalla bambola' }; stimati.push(k) }
  const mezzo = (a: string, b: string) => per(add(punti[a].xyz, punti[b].xyz), 0.5)
  for (const l of ['_S', '_D']) {
    if (!punti['spalla' + l]) metti('spalla' + l, daBambola('spalla' + l))
    if (!punti['gomito' + l]) metti('gomito' + l, punti['polso' + l] ? mezzo('spalla' + l, 'polso' + l) : daBambola('gomito' + l))
    if (!punti['polso' + l]) metti('polso' + l, daBambola('polso' + l))
    if (!punti['ginocchio' + l]) metti('ginocchio' + l, punti['caviglia' + l] && punti['anca' + l] ? mezzo('anca' + l, 'caviglia' + l) : daBambola('ginocchio' + l))
    for (const k of ['anca', 'caviglia', 'punta']) if (!punti[k + l]) metti(k + l, daBambola(k + l))
  }
  if (!punti.naso) metti('naso', daBambola('naso'))
  if (!punti.cima) metti('cima', daBambola('cima'))
  return { punti, stimati, scala: T.s }
}
