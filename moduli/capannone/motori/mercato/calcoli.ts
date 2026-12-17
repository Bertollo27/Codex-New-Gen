// I CALCOLI DEL MERCATO, funzioni pure (regola A29): nessuna lettura, nessuna scrittura. Le regole arrivano già
// risolte dal nucleo (valori spianati: { 'semplice.soglie': [...] }). Sostanza ripresa dal Codex di prima
// (server/mercato/motore.ts e scorte.ts, PR 505 e 517), riscritta per NG senza dettagli delle schede.

import type { Disponibile, Merce, Piazza } from '../../forme/mercato.ts'

export type Regole = Record<string, unknown>
export type Segno = 'abbonda' | 'scarseggia' | null

const arr = (r: Regole, k: string, d: number[]) => (Array.isArray(r[k]) ? (r[k] as unknown[]).map(Number) : d)
const num = (r: Regole, k: string, d: number) => { const v = Number(r[k]); return r[k] !== undefined && Number.isFinite(v) ? v : d }

/** Il testo senza accenti e maiuscole, per confrontare i segni di lore coi nomi. */
export const piano = (x: string) => x.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().trim()

/** Un segno di lore tocca una merce se la parola sta nel nome o nella categoria. Abbonda vince su scarseggia. */
export function segnoDi(m: Merce, p: Piazza): { segno: Segno; parola: string | null } {
  const nome = piano(m.nome), cat = piano(m.categoria ?? '')
  const tocca = (x: string) => { const q = piano(x); return !!q && (nome.includes(q) || (!!cat && cat.includes(q))) }
  const piu = (p.abbonda ?? []).find(tocca)
  if (piu) return { segno: 'abbonda', parola: piano(piu) }
  const meno = (p.scarseggia ?? []).find(tocca)
  return meno ? { segno: 'scarseggia', parola: piano(meno) } : { segno: null, parola: null }
}

export interface Valutazione { disponibile: Disponibile; prezzo: number | null; perche: string[]; segno: Segno }

/**
 * Spento e Semplice (regole decise il 12-13/12, PR 505). Spento: prezzo del manuale, tutto ovunque. Semplice: si trova ciò
 * che la grandezza del luogo permette (soglie di abitanti per grado di rarità, oltre l'ultima «su richiesta»); ciò che
 * abbonda c'è sempre e costa ×0,8; ciò che scarseggia costa ×1,5 e vuole 4 volte gli abitanti; sotto 500 abitanti ×1,2.
 * Con le scorte accese i ritocchi di prezzo del Semplice non valgono: il prezzo lo fanno le scorte.
 */
export function valuta(r: Regole, m: Merce, p: Piazza, conScorte = false): Valutazione {
  const perche: string[] = []
  let prezzo = m.prezzo !== null && m.prezzo > 0 ? m.prezzo * num(r, 'prezzi.ricarico', 1) : null
  if (String(r.modo) !== 'semplice') return { disponibile: 'si', prezzo, perche, segno: null }
  const ab = Math.max(0, Math.floor(p.abitanti ?? 0))
  const soglie = arr(r, 'semplice.soglie', [0, 1000, 5000, 25000])
  const { segno, parola } = segnoDi(m, p)
  let soglia = m.grado >= 0 && m.grado < soglie.length ? soglie[Math.floor(m.grado)] : null
  if (segno === 'scarseggia' && soglia !== null) soglia = Math.max(soglia, 1) * num(r, 'semplice.scarsitaSoglia', 4)
  let disponibile: Disponibile = 'si'
  if (segno === 'abbonda') perche.push(`Abbonda qui (${parola})`)
  else if (soglia === null) { disponibile = 'su richiesta'; perche.push('Troppo raro per un mercato: solo su richiesta o in un\'avventura') }
  else if (ab < soglia) { disponibile = 'no'; perche.push(`Servono ${soglia} abitanti, qui ${ab}`) }
  if (segno === 'scarseggia') perche.push(`Scarseggia qui (${parola})`)
  if (prezzo !== null && !conScorte) {
    if (segno === 'abbonda') prezzo *= num(r, 'semplice.abbonda', 0.8)
    if (segno === 'scarseggia') prezzo *= num(r, 'semplice.scarseggia', 1.5)
    if (ab < num(r, 'semplice.piccolo', 500)) { prezzo *= num(r, 'semplice.ricaricoPiccoli', 1.2); perche.push('Luogo piccolo: prezzi più alti') }
  }
  return { disponibile, prezzo, perche, segno }
}

// ---------- scorte (prova del 13/12, PR 517: ACKS, Patrician, X4, Mount & Blade II) ----------

/** Pezzi al mese per fascia di prezzo e classe di mercato (ACKS): un decimale = probabilità che ce ne sia uno. */
export const PEZZI_BASE: Record<string, number[]> = {
  classe1: [1700, 100, 15, 7, 2, 0.1], classe2: [585, 30, 5, 2, 1, 0.05], classe3: [260, 15, 2, 1, 0.25, 0.02],
  classe4: [65, 5, 1, 0.25, 0.1, 0], classe5: [30, 1, 0.25, 0.1, 0.05, 0], classe6: [10, 1, 0.1, 0.05, 0.01, 0],
}

/** La classe di mercato dagli abitanti (I…VI, alla ACKS): 1 = capitale. */
export function classeDi(r: Regole, abitanti: number): number {
  const soglie = arr(r, 'classi.abitanti', [100000, 25000, 8750, 3000, 1250, 0])
  const i = soglie.findIndex((s) => abitanti >= s)
  return (i < 0 ? soglie.length - 1 : i) + 1
}

/** Quanti pezzi ci sono di solito: classe del luogo × fascia del prezzo, × 3 se abbonda e × 0,3 se scarseggia. */
export function scortaNormale(r: Regole, abitanti: number, prezzo: number, segno: Segno): number {
  const fasce = arr(r, 'fasce.prezzi', [1, 10, 100, 1000, 10000])
  let i = fasce.findIndex((x) => prezzo <= x)
  if (i < 0) i = fasce.length
  const classe = `classe${classeDi(r, abitanti)}`
  const q = arr(r, `fasce.${classe}`, PEZZI_BASE[classe] ?? [])[i] ?? 0
  return q * (segno === 'abbonda' ? num(r, 'lore.abbonda', 3) : segno === 'scarseggia' ? num(r, 'lore.scarseggia', 0.3) : 1)
}

/** Il moltiplicatore del prezzo dal rapporto scorta / normale: a gradini (Patrician) o in linea (X4), fra minimo e massimo. */
export function fattorePrezzo(r: Regole, rapporto: number): number {
  const min = num(r, 'curva.minimo', 0.5), max = num(r, 'curva.massimo', 2)
  const tra = (x: number) => Math.max(min, Math.min(max, x))
  if (r['curva.modo'] === 'lineare') return tra(max - (max - min) * Math.min(1, Math.max(0, rapporto) / 2))
  const s = arr(r, 'curva.soglie', [0.33, 1, 2, 3]), f = arr(r, 'curva.fattori', [2, 1.4, 1, 0.7, 0.5])
  if (rapporto <= 0) return tra(f[0])
  for (let i = 0; i < s.length; i++) {
    const da = i ? s[i - 1] : 0
    if (rapporto <= s[i]) return tra(f[i] - (f[i] - f[i + 1]) * ((rapporto - da) / (s[i] - da)))
  }
  return tra(f[f.length - 1])
}

/**
 * La scorta adesso: ogni giorno recupera la quota della differenza col normale. Si conta a minuti (un giorno = la quota
 * intera, mezzo giorno la sua metà composta), così chi compra spesso non ferma il recupero. Si calcola, non si scrive.
 */
export function scortaAdesso(r: Regole, normale: number, q: number, dal: number, adesso: number): number {
  const giorni = Math.max(0, (adesso - dal) / 1440)
  const rit = Math.max(0, Math.min(1, num(r, 'ritorno.perGiorno', 0.1)))
  return normale + (q - normale) * Math.pow(1 - rit, giorni)
}

/**
 * Il prezzo di uno scambio pezzo per pezzo: chi compra fa salire il prezzo a ogni pezzo, chi vende lo fa scendere e
 * prende solo la quota di vendita. Senza scorte (normale null) il prezzo resta quello dell'offerta.
 */
export function contoScambio(r: Regole, base: number, normale: number | null, scorta: number, quantita: number, quotaVendita: number) {
  let q = scorta, totale = 0
  const n = Math.abs(quantita)
  for (let i = 0; i < n; i++) {
    const f = normale ? fattorePrezzo(r, q / normale) : 1
    totale += base * f * (quantita > 0 ? 1 : quotaVendita)
    q += quantita > 0 ? -1 : 1
  }
  return { totale: Math.round(totale * 100) / 100, scorta: q }
}

/**
 * Il vantaggio del mestiere del mercante (Nico 17/12/2026: deve poter andare in profitto; salendo di grado ottiene più
 * facilmente sconti). Sconto su ciò che compra e quota più alta su ciò che vende, crescono col grado fino a un tetto.
 */
export function vantaggioMercante(r: Regole, grado: number): { sconto: number; quota: number } {
  const g = Math.max(0, Number.isFinite(grado) ? grado : 0)
  const base = Math.max(0, Math.min(1, num(r, 'vendita.quota', 0.5)))
  const sconto = Math.max(0, Math.min(num(r, 'mercante.scontoMassimo', 0.2), g * num(r, 'mercante.scontoPerGrado', 0.02)))
  const quota = Math.max(base, Math.min(Math.max(base, num(r, 'mercante.quotaMassima', 0.9)), base + g * num(r, 'mercante.quotaPerGrado', 0.05)))
  return { sconto: Math.round(sconto * 1e6) / 1e6, quota: Math.round(quota * 1e6) / 1e6 }
}
