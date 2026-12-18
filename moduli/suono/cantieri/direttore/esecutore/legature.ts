// Le legature fra le note dal vivo: pura matematica sui tempi, la usano il concerto e il riascolto (web.ts).
import type { NotaDaSuonare } from './resa.ts'

/** Una battuta da suonare: note con tempi in secondi dall'inizio della battuta (dall'improvvisatore). */
export interface BattutaDaSuonare { n?: number; durata: number; note: { strumento: string; midi: number; t: number; d: number; vel: number; articolazione: NotaDaSuonare['articolazione']; accordo?: number; tolta?: boolean; strato?: string }[] }

/** LE LEGATURE FRA NOTE (regola delle micropause, Nico 18/12/2026): una nota legata che parte dove finisce la nota
 *  legata precedente dello stesso strumento e strato entra dal suo attacco già avviato (R4), senza riattaccare né
 *  lasciare silenzio; vale anche a cavallo delle battute. fine = dove finisce l'ultima nota legata di ogni voce. */
/** quanto prima entra una nota legata (uguale alla salita di R4 in resa.ts) */
export const ANTICIPO = 0.03

export function lega(b: BattutaDaSuonare, inizio: number, fine: Map<string, number>): (NotaDaSuonare & { strumento: string })[] {
  const out: (NotaDaSuonare & { strumento: string })[] = []
  const ordinate = b.note.filter((n) => !n.tolta).slice().sort((x, y) => x.t - y.t)
  const gruppo = new Map<string, { a: number; prima: number | undefined }>() // le note di un accordo partono insieme
  for (const n of ordinate) {
    const k = `${n.strumento}|${n.strato ?? ''}`, a = inizio + n.t, z = a + n.d, g = gruppo.get(k)
    const stesso = g !== undefined && Math.abs(g.a - a) < 0.001, prima = stesso ? g.prima : fine.get(k)
    if (!stesso) gruppo.set(k, { a, prima })
    const legatoIn = n.articolazione === 'legato' && prima !== undefined && Math.abs(a - prima) < 0.06
    // la nota legata entra 30 ms prima, così la sua salita è finita quando la precedente lascia il posto alla coda
    const anticipo = legatoIn ? ANTICIPO : 0
    out.push({ strumento: n.strumento, midi: n.midi, inizio: a - anticipo, durata: n.d + anticipo, forza: n.vel, articolazione: n.articolazione, accordo: n.accordo, legatoIn })
    if (n.articolazione === 'legato') fine.set(k, stesso ? Math.max(fine.get(k) ?? z, z) : z); else fine.delete(k)
  }
  return out
}
