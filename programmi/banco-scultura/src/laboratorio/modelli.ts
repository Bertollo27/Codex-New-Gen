// MODELLI NUOVI: una ricetta di partenza (un blocco da scolpire, simmetrico o no) e la fusione di due sculture in una.
// Più sculture sullo stesso tavolo restano pezzi separati; «Fondi» le unisce in una sola, con un raccordo fra le masse.
import type { Massa, Ricetta, V3, Versione } from '../forme/ricetta.ts'
import * as A from './archivio.ts'
import * as K from './controlli.ts'
import { ErroreComune } from './errori.ts'
import { grigliaPer } from '../motore/griglia.ts'
export { grigliaPer }

/** La ricetta di un modello nuovo: un blocco alto «altezza» (m), coi piedi a 0, da scolpire. */
export function ricettaNuova (nome: string, altezza: number, simmetrica: boolean, forma: 'blocco' | 'sfera'): Ricetta {
  if (!(altezza >= 0.05 && altezza <= 3)) throw new ErroreComune('Altezza fuori misura (fra 5 cm e 3 m)', 'BS-0001')
  const h = altezza, larg = Math.max(0.1, h * 0.45), prof = Math.max(0.08, h * 0.3)
  const R: V3 = forma === 'sfera' ? [h / 2, h / 2, h / 2] : [larg / 2, prof / 2, h / 2]
  const blocco: Massa = { id: 'blocco', nome: forma === 'sfera' ? 'Sfera' : 'Blocco', tipo: 'ell', C: [0, 0, h / 2], R, n: forma === 'sfera' ? 2 : 4, gruppo: 'Masse' }
  return K.ricetta({
    formato: 'scultura-ricetta/1', nome, simmetrica,
    griglia: grigliaPer([-R[0] * 1.4, -R[1] * 1.6, 0], [R[0] * 1.4, R[1] * 1.6, h * 1.15]),
    raccordo: 0.02, gruppi: { Masse: '#c9b49a' }, base: [], masse: [blocco],
  })
}

/** La scatola che contiene le masse di una ricetta (larga quanto serve, col margine delle misure). */
function scatola (r: Ricetta): [V3, V3] {
  const lo: V3 = [Infinity, Infinity, Infinity], hi: V3 = [-Infinity, -Infinity, -Infinity]
  const metti = (p: V3, m: number) => { for (let i = 0; i < 3; i++) { lo[i] = Math.min(lo[i], p[i] - m); hi[i] = Math.max(hi[i], p[i] + m) } }
  for (const m of [...r.base, ...r.masse]) {
    if (m.tipo === 'ell') metti(m.C!, Math.max(...m.R!) + (m.k ?? 0.01))
    else { const g = m.tipo === 'fuso' ? Math.max(m.rw!, m.rd!) : m.r!; metti(m.A!, g + 0.01); metti(m.B!, g + 0.01) }
  }
  // la griglia vecchia resta dentro: i ritocchi vivono lì
  const g = r.griglia
  metti([g.lo[0] + 0.03, g.lo[1] + 0.03, g.lo[2] + 0.03], 0); metti([g.lo[0] + (g.n[0] - 1) * g.passo - 0.03, g.lo[1] + (g.n[1] - 1) * g.passo - 0.03, g.lo[2] + (g.n[2] - 1) * g.passo - 0.03], 0)
  return [lo, hi]
}

/** Fonde la scultura «altra» in quella «codice»: masse e ritocchi di tutte e due in una versione nuova di «codice». */
export function fondi (ctx: A.Contesto, codice: string, altra: string): Versione {
  if (codice === altra) throw new ErroreComune('Una scultura non si fonde con sé stessa', 'BS-0004')
  const ultima = (c: string) => { const a = A.apri(ctx, c); const v = [...a.versioni].reverse().find((x) => !x.annullata)!; return { s: a.scultura, v } }
  const a = ultima(codice), b = ultima(altra), ra = a.v.ricetta, rb = b.v.ricetta
  if (ra.volume || rb.volume) throw new ErroreComune('Le sculture nate da un modello importato non si fondono ancora', 'BS-0016')
  const ids = new Set([...ra.base, ...ra.masse].map((m) => m.id))
  const rinomina = (m: Massa): Massa => { let id = m.id, n = 2; while (ids.has(id)) id = `${m.id.slice(0, 36)}-${n++}`; ids.add(id); return { ...structuredClone(m), id } }
  const simmetrica = ra.simmetrica !== false && rb.simmetrica !== false
  const [la, ha] = scatola(ra), [lb, hb] = scatola(rb)
  const lo = [0, 1, 2].map((i) => Math.min(la[i], lb[i])) as V3, hi = [0, 1, 2].map((i) => Math.max(ha[i], hb[i])) as V3
  const r: Ricetta = K.ricetta({
    ...structuredClone(ra), simmetrica,
    griglia: grigliaPer(lo, hi, Math.min(ra.griglia.passo, rb.griglia.passo)),
    gruppi: { ...(rb.gruppi ?? {}), ...(ra.gruppi ?? {}) },
    base: [...structuredClone(ra.base), ...rb.base.map(rinomina)],
    masse: [...structuredClone(ra.masse), ...rb.masse.map(rinomina)],
  })
  return A.salvaVersione(ctx, codice, { da: 'nico', nota: `Fusa con ${b.s.codice} · ${b.s.nome}`, ricetta: r, tratti: [...a.v.tratti, ...b.v.tratti] })
}
