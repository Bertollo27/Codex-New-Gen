// L'INFLUENZA SULLE AREE DEL MOTORE POLITICO (capannone, tappa 4; regole in SCHEDA.md). Per ogni area e ogni fazione
// un valore 0-100; più fazioni convivono. Controlla l'area chi supera la soglia (50) con un margine (15) sulla seconda,
// altrimenti l'area è contesa. L'influenza si eredita a matrioska: un quartiere parte da quella della città, e chi la
// scrive sull'area (master, esito di quest, mossa) la stacca per quella fazione. Tutto è un fatto «influenza» sul
// giornale (un valore fissato o uno spostamento), quindi annullabile; i giocatori non vedono mai i numeri.

import type { Fatto, Origine } from '../../forme/fatti.ts'
import type { Controllo, ControlloPerGiocatori, Influenza as InfluenzaArea } from '../../forme/influenza.ts'
import type { Giornale } from '../giornale/giornale.ts'
import { dado, figlio } from '../../banco/seme.ts'
import type { Politica } from './politica.ts'

export const INFLUENZA = 'influenza'
const num = (v: unknown, d: number) => (typeof v === 'number' && Number.isFinite(v) ? v : d)
const tieniIn = (x: number) => Math.max(0, Math.min(100, Math.round(x)))

export interface OpzioniInfluenza {
  /** L'area madre di un'area (dall'Atlante: quartiere → città → regione). Di base nessuna. */
  padre?: (area: string) => string | null
  da?: string
}

export class Influenza {
  readonly giornale: Giornale
  readonly politica: Politica
  private padre: (area: string) => string | null
  private firma: string
  /** area → fazione → fatti «influenza» in ordine */
  private fatti = new Map<string, Map<string, Fatto[]>>()
  /** fatto causa → fatti nati da lui */
  private nati = new Map<string, string[]>()
  private memo = new Map<string, number>()
  private smetti: () => void

  constructor(politica: Politica, o: OpzioniInfluenza = {}) {
    this.politica = politica
    this.giornale = politica.giornale
    this.padre = o.padre ?? (() => null)
    this.firma = o.da ?? 'politica-influenza'
    for (const f of this.giornale.leggi({ generi: [INFLUENZA], limite: 1_000_000 }).reverse()) this.tieni(f)
    this.smetti = this.giornale.ascolta(this.firma, '*', (f, cosa) => this.alFatto(f, cosa))
  }

  chiudi(): void { this.smetti() }

  // ---------- scrivere ----------

  /** Fissa l'influenza di una fazione su un'area (mano del master, esito di quest): l'area si stacca dalla madre. */
  imposta(fazione: string, area: string, valore: number, quando: number, o: { origine?: Origine; motivo?: string; per?: string; segreto?: boolean } = {}): Fatto {
    return this.scrivi(fazione, area, { valore: tieniIn(valore) }, quando, o)
  }

  /** Sposta l'influenza (esiti, mosse): parte dal valore di adesso, anche se ereditato, e da lì l'area è staccata. */
  sposta(fazione: string, area: string, delta: number, quando: number, o: { origine?: Origine; motivo?: string; per?: string; segreto?: boolean } = {}): Fatto {
    if (!Number.isFinite(delta) || !Math.round(delta)) throw new Error('Uno spostamento di influenza vuole un numero diverso da zero')
    const dati: Record<string, number> = { delta: Math.round(delta) }
    // la prima volta sull'area si scrive il punto di partenza ereditato, così l'Annulla torna esattamente lì
    if (!this.fatti.get(area)?.get(fazione)?.length) dati.base = this.valore(fazione, area)
    return this.scrivi(fazione, area, dati, quando, o)
  }

  /**
   * L'influenza di partenza di un'area alla nascita del mondo: chi governa la sua parte grossa, le altre fazioni un po'
   * ciascuna, dal seme. Le fazioni con un valore già scritto restano come sono.
   */
  semina(area: string, voci: { fazione: string; base?: number; governa?: boolean }[], quando: number, seme: number, origine: Origine = 'motore'): InfluenzaArea[] {
    const d = dado(figlio(seme, `influenza/${area}`))
    for (const v of voci) {
      if (this.fatti.get(area)?.get(v.fazione)?.length) continue
      const valore = v.base ?? (v.governa ? d.intero(55, 75) : d.intero(3, 30))
      this.imposta(v.fazione, area, valore, quando, { origine, motivo: 'partenza' })
    }
    return this.influenze(area)
  }

  private scrivi(fazione: string, area: string, dati: Record<string, number>, quando: number, o: { origine?: Origine; motivo?: string; per?: string; segreto?: boolean }): Fatto {
    if (!this.politica.fazione(fazione)) throw new Error(`Fazione sconosciuta: ${fazione}`)
    if (!area?.trim()) throw new Error("L'influenza vuole un'area")
    const d: Record<string, string | number> = { ...dati }
    if (o.motivo) d.motivo = o.motivo.slice(0, 120)
    if (o.per) d.per = o.per
    return this.giornale.scrivi({ genere: INFLUENZA, chi: [fazione], dove: area, quando, segreto: o.segreto === true, origine: o.origine ?? 'motore', da: this.firma, dati: d })
  }

  // ---------- leggere ----------

  /** L'influenza di una fazione su un'area: la sua se scritta, altrimenti quella dell'area madre (matrioska), altrimenti 0. */
  valore(fazione: string, area: string): number {
    const k = `${fazione}|${area}`
    const m = this.memo.get(k)
    if (m !== undefined) return m
    const propri = this.fatti.get(area)?.get(fazione)
    const p = this.padre(area)
    const ereditato = () => (p && p !== area ? this.valore(fazione, p) : 0)
    let v: number
    if (propri?.length) {
      // staccata: parte dal valore fissato o dalla base scritta al primo spostamento (se annullata, dall'area madre)
      v = typeof propri[0].dati.base === 'number' ? propri[0].dati.base : typeof propri[0].dati.valore === 'number' ? 0 : ereditato()
      for (const f of propri) v = typeof f.dati.valore === 'number' ? f.dati.valore : tieniIn(v + num(f.dati.delta, 0))
    } else v = ereditato()
    this.memo.set(k, v)
    return v
  }

  /** Le fazioni con influenza su un'area (proprie o ereditate), dalla più forte. */
  influenze(area: string): InfluenzaArea[] {
    const fazioni = new Set<string>()
    for (let a: string | null = area, giri = 0; a && giri < 20; a = this.padre(a), giri++) for (const f of this.fatti.get(a)?.keys() ?? []) fazioni.add(f)
    return [...fazioni].filter((f) => this.politica.fazione(f)).map((f) => ({ fazione: f, area, valore: this.valore(f, area), propria: !!this.fatti.get(area)?.get(f)?.length }))
      .filter((x) => x.valore > 0).sort((a, b) => b.valore - a.valore || (a.fazione < b.fazione ? -1 : 1))
  }

  /** Chi controlla l'area: sopra la soglia e col margine sulla seconda; altrimenti contesa, o libera se nessuno ha influenza. */
  controllo(area: string): Controllo {
    const v = this.politica.regoleDi('')
    const soglia = num(v['influenza.soglia'], 50), margine = num(v['influenza.margine'], 15)
    const [prima, seconda] = this.influenze(area)
    if (!prima) return { area, stato: 'libera', fazione: null, valore: 0, margine: 0 }
    const m = prima.valore - (seconda?.valore ?? 0)
    if (prima.valore > soglia && m >= margine) return { area, stato: 'controllata', fazione: prima.fazione, valore: prima.valore, margine: m }
    return { area, stato: 'contesa', fazione: null, valore: prima.valore, margine: m }
  }

  /** La condizione per nodi ed eventi («se la Gilda controlla il Porto…»). */
  controlla(fazione: string, area: string): boolean { return this.controllo(area).fazione === fazione }

  /** Quello che vede un giocatore (Nico 17/12, domanda 7): chi controlla se conosce la fazione; mai numeri. */
  perGiocatori(persona: string, area: string): ControlloPerGiocatori {
    const c = this.controllo(area)
    const f = c.fazione ? this.politica.fazione(c.fazione) : null
    return { area, stato: c.stato, fazione: f && this.politica.conosce(persona, f.codice) ? f.nome : null }
  }

  // ---------- giornale ----------

  private tieni(f: Fatto): void {
    if (f.annullato) return
    const area = f.dove ?? '', fz = f.chi[0]
    const perArea = this.fatti.get(area) ?? this.fatti.set(area, new Map()).get(area)!
    ;(perArea.get(fz) ?? perArea.set(fz, []).get(fz)!).push(f)
    if (typeof f.dati.per === 'string') (this.nati.get(f.dati.per) ?? this.nati.set(f.dati.per, []).get(f.dati.per)!).push(f.codice)
    this.memo.clear()
  }

  private alFatto(f: Fatto, cosa: 'scritto' | 'annullato'): void {
    if (cosa === 'annullato') {
      if (f.genere === INFLUENZA) {
        const l = this.fatti.get(f.dove ?? '')?.get(f.chi[0])
        if (l) l.splice(0, l.length, ...l.filter((x) => x.codice !== f.codice))
        this.memo.clear()
      }
      // annullata una causa (una mossa, un esito), si annulla l'influenza che aveva spostato
      const figli = this.nati.get(f.codice) ?? []
      this.nati.delete(f.codice)
      for (const c of [...figli].reverse()) if (!this.giornale.fatto(c)?.annullato) this.giornale.annulla(c, `annullato ${f.codice}`)
      return
    }
    if (f.genere === INFLUENZA) this.tieni(f)
  }
}
