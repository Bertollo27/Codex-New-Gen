// IL COMPOSITORE (cantiere Compositore, passo F27): dal clima scrive la musica una sezione alla volta.
// Il clima è quello del modello del direttore (Nico 15/12/2026): umore da −100 a 100, tensione da 0 a 100, colore
// (una parola). Il compositore sceglie il mood più vicino, quindi il brano e le sue variazioni, e scrive TUTTI gli
// strati della sezione: la tensione la applica chi suona, strato per strato, con la soglia che ogni strato porta.
// Il direttore decide quando chiedere la sezione dopo; qui c'è solo la scrittura.
import { Improvvisatore, MOOD, METRI, type Battuta, type Capacita } from './improvvisatore/improvvisatore.ts'

export const COLORI = ['rustico', 'naturale', 'sacro', 'arcano', 'marziale', 'nobile', 'cupo'] as const
export type Colore = (typeof COLORI)[number]
export interface Clima { umore: number; tensione: number; colore: Colore }
export interface Strato { nome: string; soglia: number; ruolo: string; strumento: string }
/** tonica = classe di nota 0-11 (0 = do), modo dalla terza della scala; battito = durata in secondi di un tempo del metro. */
export interface Sezione { brano: string; nome_brano: string; sezione: string; mood: string; metro: string; tonica: number; modo: 'maggiore' | 'minore'; battito: number; battute: Battuta[]; strati: Strato[]; perche: string[] }

// Dove sta ogni mood nel clima: il suo umore e i colori che gli si addicono.
const POSTO: Record<string, { umore: number; colori: Colore[] }> = {
  allegro: { umore: 60, colori: ['rustico'] },
  festoso: { umore: 80, colori: ['rustico', 'nobile'] },
  sereno: { umore: 30, colori: ['naturale', 'rustico'] },
  naturale: { umore: 10, colori: ['naturale'] },
  malinconico: { umore: -50, colori: ['rustico', 'naturale'] },
  notturno: { umore: -10, colori: ['naturale', 'arcano'] },
  misterioso: { umore: -20, colori: ['arcano', 'naturale'] },
  solenne: { umore: 0, colori: ['sacro', 'nobile'] },
  nobile: { umore: 30, colori: ['nobile'] },
  cupo: { umore: -70, colori: ['cupo', 'arcano'] },
  teso: { umore: -40, colori: ['marziale', 'cupo'] },
  epico: { umore: 10, colori: ['marziale', 'nobile'] },
}

/** Il mood più vicino al clima: conta l'umore, poi il colore, poi la tensione abituale del mood. */
export function moodDelClima(c: Clima): { mood: string; perche: string } {
  if (!COLORI.includes(c.colore)) throw new Error(`Colore sconosciuto: ${c.colore}`)
  let meglio = 'sereno', punti = Infinity
  for (const [k, p] of Object.entries(POSTO)) {
    const d = Math.abs(p.umore - c.umore) / 200 + (p.colori.includes(c.colore) ? 0 : 0.6) + Math.abs(MOOD[k].tensione - c.tensione) / 400
    if (d < punti) { punti = d; meglio = k }
  }
  return { mood: meglio, perche: `clima umore ${c.umore}, tensione ${c.tensione}, ${c.colore} → mood ${MOOD[meglio].nome.toLowerCase()}` }
}

/** Il compositore di una partita: tiene il filo fra una sezione e l'altra (brano, forma, variazioni già usate). */
export class Compositore {
  private imp: Improvvisatore
  constructor(cap: Record<string, Capacita>, seme = 13) { this.imp = new Improvvisatore(cap, seme); this.imp.tutti = true }

  /** La sezione successiva per questo clima. Un brano nuovo parte solo a inizio sezione, quindi qui sempre al confine. */
  sezione(clima: Clima): Sezione {
    const { mood, perche } = moodDelClima(clima)
    this.imp.imposta(mood, clima.tensione)
    // se la sezione precedente è stata lasciata a metà, si chiude prima di cambiare
    while (!this.imp.aInizioSezione()) this.imp.battuta()
    const battute: Battuta[] = [], spiega = [perche]
    do { const b = this.imp.battuta(); battute.push(b); spiega.push(...b.perche) } while (!this.imp.aInizioSezione())
    const br = this.imp.branoInCorso(), cap = this.imp.cap
    const strati = br.strati.map((l) => ({ nome: l.id, soglia: l.soglia, ruolo: l.ruolo, strumento: strumentoDi(battute, l.id) ?? l.str }))
      .filter((s) => cap[s.strumento] !== undefined || battute.some((b) => b.note.some((n) => n.strato === s.nome)))
    const M = METRI[br.metro], modo = ((br.scala[2] - br.scala[0] + 12) % 12) === 3 ? 'minore' as const : 'maggiore' as const
    return { brano: br.id, nome_brano: br.nome, sezione: battute[0].sezione, mood, metro: br.metro, tonica: br.scala[0], modo, battito: battute[0].durata * M.beat / M.tpb, battute, strati, perche: [...new Set(spiega)] }
  }
}
const strumentoDi = (bb: Battuta[], strato: string) => { for (const b of bb) for (const n of b.note) if (n.strato === strato) return n.strumento; return undefined }
