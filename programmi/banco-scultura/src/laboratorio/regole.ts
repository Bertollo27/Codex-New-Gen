// LE REGOLE DELLO SCULTORE: da una frase di Nico (con puntina o freccia) a una versione proposta della ricetta.
// I verbi sono italiani e fissi; i nomi dei muscoli vengono dalla ricetta (campo «parole» di ogni massa), così il
// programma non conosce nessun modello. Quello che le regole non capiscono va a Claude (perClaude).
import type { Massa, Messaggio, Ricetta, V3 } from '../forme/ricetta.ts'
import { centro } from '../motore/masse.ts'
import { differenze, stendi } from '../motore/ricette.ts'
import * as A from './archivio.ts'

const VERBI: [Verbo, RegExp][] = [
  ['gonfia', /abbondant|gonfi|pien|volum|più grand|più gross|spess|marcat/],
  ['sgonfia', /meno|sgonfi|piccol|magr|sottil|riduc|asciug/],
  ['amalgama', /amalgam|fond|morbid|raccord|sfum|unisc|lega/],
  ['solco', /stacc|nett|solco|separ|defini|incid/],
  ['stendi', /stend|allung|allarg|verso|porta/],
]
export type Verbo = 'gonfia' | 'sgonfia' | 'amalgama' | 'solco' | 'stendi'

/** Le masse nominate nel testo, nell'ordine in cui compaiono (la prima è da cambiare, la seconda la meta). */
function citate (t: string, masse: Massa[]): string[][] {
  const per = new Map<string, { i: number; ids: string[] }>()
  for (const m of masse) {
    for (const p of m.parole ?? []) {
      const i = t.indexOf(p.toLowerCase()); if (i < 0) continue
      const g = per.get(p) ?? { i, ids: [] }; g.ids.push(m.id); per.set(p, g)
    }
  }
  return [...per.values()].sort((a, b) => a.i - b.i).map((g) => g.ids)
}

export interface Lettura { verbo: Verbo; quali: string[]; ricetta: Ricetta; diff: string[] }

/** Legge un messaggio e cambia una copia della ricetta. null se non capisce o non cambia niente di visibile. */
export function leggi (m: Pick<Messaggio, 'testo' | 'masse' | 'freccia' | 'famiglia'>, r0: Ricetta): Lettura | { capito: false; perche: string } {
  const t = (m.testo || '').toLowerCase(), r = structuredClone(r0)
  const verbo = VERBI.find(([, re]) => re.test(t))?.[0] ?? (m.freccia ? 'stendi' : null)
  const cit = citate(t, r.masse)
  let quali = m.masse?.length ? [...m.masse] : cit.flat()
  if (verbo === 'stendi' && !m.freccia && cit.length >= 2) quali = cit[0]
  if (verbo === 'amalgama' && m.masse?.length) quali = [...new Set([...quali, ...cit.flat()])]
  const trova = (id: string) => r.masse.find((x) => x.id === id)
  // famiglia: una mossa su un addominale vale per tutti gli addominali
  quali = [...new Set(quali.flatMap((id) => { const f = m.famiglia === false ? undefined : trova(id)?.famiglia; return f ? r.masse.filter((x) => x.famiglia === f).map((x) => x.id) : [id] }))].filter((id) => trova(id))
  if (!quali.length) return { capito: false, perche: 'Non capisco su quale muscolo vuoi lavorare: lo passo a Claude. Puoi anche aggiungere una puntina.' }
  if (!verbo) return { capito: false, perche: 'Non conosco ancora una regola per questa correzione: la passo a Claude, che risponde qui con una versione nuova.' }
  for (const id of quali) {
    const x = trova(id)!
    if (verbo === 'gonfia' || verbo === 'sgonfia') {
      const s = verbo === 'gonfia' ? 1.2 : 0.85
      if (x.tipo === 'ell') { x.R![1] *= s; x.R![0] *= 1 + (s - 1) * 0.4 } else if (x.tipo === 'fuso') { x.rd! *= s; x.rw! *= 1 + (s - 1) * 0.4 } else x.r! *= s
    } else if (verbo === 'amalgama') x.k = Math.max(x.k ?? 0.005, 0.02)
    else if (verbo === 'solco') x.k = 0.0015
    else {
      let d: V3
      if (m.freccia) { d = [0, 1, 2].map((i) => m.freccia![1][i] - m.freccia![0][i]) as V3; if (m.freccia[0][0] < 0) d[0] *= -1 } else {
        const meta = cit[1]?.map(trova).filter((y): y is Massa => !!y); if (!meta?.length) continue
        const cM = centro(meta[0]), cS = centro(x); d = [0, 1, 2].map((i) => (cM[i] - cS[i]) * 0.3) as V3; d[1] = 0; d[2] *= 0.25 // resta sulla superficie
      }
      stendi(x, d)
    }
  }
  const diff = differenze(r0, r)
  if (!diff.length) return { capito: false, perche: 'La regola non cambia niente di visibile: lo passo a Claude.' }
  return { verbo, quali, ricetta: r, diff }
}

/** Dal messaggio salvato alla risposta delle regole: una versione proposta, oppure il passaggio a Claude. */
export function rispondi (ctx: A.Contesto, codice: string, id: string, base: number): { risposta: Messaggio; versione?: number } {
  const m = A.chat(ctx, codice).find((x) => x.id === id)
  if (!m) return { risposta: A.scrivi(ctx, codice, { chi: 'regole', testo: 'Messaggio non trovato.' }) }
  const v = A.versione(ctx, codice, base), l = leggi(m, v.ricetta)
  if (!('verbo' in l)) {
    A.cambiaMessaggio(ctx, codice, id, (x) => { x.perClaude = true })
    return { risposta: A.scrivi(ctx, codice, { chi: 'regole', testo: l.perche, risponde: id }) }
  }
  const nomi = l.quali.map((q) => l.ricetta.masse.find((x) => x.id === q)?.nome).filter(Boolean).join(', ')
  const nv = A.salvaVersione(ctx, codice, { da: 'regole', nota: `«${(m.testo || l.verbo).slice(0, 60)}»`, ricetta: l.ricetta, tratti: v.tratti })
  const risposta = A.scrivi(ctx, codice, { chi: 'regole', testo: `Ho letto: ${l.verbo} su ${nomi}. È la v${nv.n}, guarda «Versione prima» per il confronto.`, lista: l.diff, proposta: nv.n, risponde: id, versione: nv.n })
  return { risposta, versione: nv.n }
}
