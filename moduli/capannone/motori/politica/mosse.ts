// LE MOSSE DELLE FAZIONI (capannone, motore politico tappa 5; regole decise da Nico il 17/12/2026 in SCHEDA.md). Una
// volta a settimana ogni fazione attiva fa una mossa, scelta da un grosso catalogo secondo le sue ATTITUDINI (il suo modo
// tipico di comportarsi): espandersi, commerciare, spiare, ricattare, calunniare, intimidire, fino al complotto e
// all'assassinio. Per cominciare l'impatto è moderato (profilo). L'esito lo tira il dado del seme, pesato dalle risorse
// (ricchezza e forza 0-100) e dall'influenza. Le mosse piccole partono da sole; le grosse restano proposte per la card
// del master (Nico 17/12, 2B). Ogni mossa è un fatto «mossa-fazione» (segreto se la mossa lo è) con uno spunto per il
// master; i suoi effetti (influenza, risorse, fatti fra fazioni per le relazioni, una morte) nascono da lei e si annullano
// con lei.

import type { Fatto, FattoNuovo, Origine } from '../../forme/fatti.ts'
import type { Giornale } from '../giornale/giornale.ts'
import { dado, figlio, impronta } from '../../banco/seme.ts'
import type { Politica } from './politica.ts'
import type { Governi } from './governi.ts'
import type { Influenza } from './influenza.ts'
import CATALOGO from './mosse.json' with { type: 'json' }

export const MOSSA = 'mossa-fazione'
export const RISORSA = 'risorsa'
export const ATTITUDINE = 'attitudine'
export const SETTIMANA = 'mosse-settimana'
export const PROPOSTA = 'mossa-proposta'
export const ESITO = 'mossa-esito'
const PROPRI = [MOSSA, RISORSA, ATTITUDINE, SETTIMANA, PROPOSTA, ESITO]
const GIORNO = 1440
const num = (v: unknown, d: number) => (typeof v === 'number' && Number.isFinite(v) ? v : d)
const tieniIn = (x: number) => Math.max(0, Math.min(100, Math.round(x)))

export type Risorsa = 'ricchezza' | 'forza'
export type Bersaglio = 'area' | 'se' | 'rivale' | 'nemico' | 'alleato' | 'amico' | 'governo' | 'capo-rivale'
export interface Effetti {
  influenza?: number; influenzaBersaglio?: number; ricchezza?: number; forza?: number; ricchezzaBersaglio?: number; forzaBersaglio?: number
  /** Il genere del fatto fra la fazione e il bersaglio, per le relazioni (dal loro catalogo). */
  fatto?: string
  /** Il fatto che resta solo se la mossa (segreta) fallisce e viene scoperta. */
  fattoSeScoperta?: string
  /** La mossa uccide il bersaglio (persona): passa dai governi (i PNG legati alla storia scompaiono). */
  morte?: boolean
}
export interface Mossa {
  id: string; nome: string; attitudini: string[]; bersaglio: Bersaglio; usa: Risorsa | 'influenza'; riuscita: number
  segreta: boolean; grossa: boolean; richiede?: Partial<Record<Risorsa, number>>; effetti: Effetti; spunto: string
}
export interface Attitudine { id: string; nome: string; descrizione: string }
export interface Catalogo { attitudini: Attitudine[]; mosse: Mossa[] }

/** Una proposta di mossa grossa, per la card del master. */
export interface PropostaMossa { codice: string; fazione: string; mossa: string; nome: string; bersaglio: string | null; area: string | null; probabilita: number; spunto: string; quando: number }
/** Una mossa fatta, per il master (spunti) e per le prove. */
export interface MossaFatta { codice: string; fazione: string; mossa: string; esito: 'riuscita' | 'fallita' | 'scoperta'; bersaglio: string | null; area: string | null; segreta: boolean; spunto: string; quando: number }

export interface OpzioniMosse {
  influenza: Influenza
  governi?: Governi
  /** Il seme della campagna. */
  seme: number
  /** Le aree in cui le fazioni si muovono (dall'Atlante). */
  aree: () => string[]
  catalogo?: Catalogo
  /** Ricchezza e forza 0-100 da oro e soldati (tappa 6, i patrimoni); senza, una partenza dal seme più gli spostamenti. */
  risorse?: (fazione: string, r: Risorsa) => number
  da?: string
}

export class Mosse {
  readonly giornale: Giornale
  readonly politica: Politica
  readonly catalogo: Catalogo
  private inf: Influenza
  private gv: Governi | null
  private seme: number
  private aree: () => string[]
  private firma: string
  private perId: Map<string, Mossa>
  private ultima = -1
  private aperte = new Map<string, Fatto>()
  private attitudiniScritte = new Map<string, Fatto[]>()
  private risorse = new Map<string, Fatto[]>()
  private nati = new Map<string, string[]>()
  private memo = new Map<string, number>()
  private smetti: () => void
  private fonte: ((fazione: string, r: Risorsa) => number) | null

  constructor(politica: Politica, o: OpzioniMosse) {
    this.fonte = o.risorse ?? null
    this.politica = politica
    this.giornale = politica.giornale
    this.catalogo = o.catalogo ?? (CATALOGO as Catalogo)
    this.perId = new Map(this.catalogo.mosse.map((m) => [m.id, m]))
    this.inf = o.influenza
    this.gv = o.governi ?? null
    this.seme = o.seme >>> 0
    this.aree = o.aree
    this.firma = o.da ?? 'politica-mosse'
    for (const f of this.giornale.leggi({ generi: PROPRI, limite: 1_000_000 }).reverse()) this.tieni(f)
    for (const f of this.giornale.leggi({ generi: [SETTIMANA], annullati: true, limite: 1 })) this.ultima = Math.max(this.ultima, num(f.dati.settimana, -1))
    for (const f of this.giornale.leggi({ generi: ['morte', ...new Set(this.catalogo.mosse.flatMap((m) => [m.effetti.fatto, m.effetti.fattoSeScoperta]).filter((x): x is string => !!x))], limite: 1_000_000 }).reverse()) {
      if (f.da === this.firma && typeof f.dati.per === 'string') this.nasce(f.dati.per, f.codice)
    }
    this.smetti = this.giornale.ascolta(this.firma, '*', (f, cosa) => this.alFatto(f, cosa))
  }

  chiudi(): void { this.smetti() }

  private regola(k: string, d: number): number { return num(this.politica.regoleDi('')[`mosse.${k}`], d) }

  // ---------- attitudini e risorse ----------

  /** Le attitudini di una fazione: quelle scritte (storia, lore, master), altrimenti due dal seme. */
  attitudini(fazione: string): string[] {
    const scritte = this.attitudiniScritte.get(fazione)?.at(-1)
    if (scritte) return String(scritte.dati.attitudini).split('|').filter(Boolean)
    const ids = this.catalogo.attitudini.map((a) => a.id)
    const d = dado(figlio(this.seme, `attitudini/${fazione}`))
    const a = d.scegli(ids)
    return [a, d.scegli(ids.filter((x) => x !== a))]
  }
  /** Storia, lore o master danno le attitudini di una fazione (la sua scheda). Annullabile. */
  imposta(fazione: string, attitudini: string[], quando: number, origine: Origine = 'master'): Fatto {
    if (!this.politica.fazione(fazione)) throw new Error(`Fazione sconosciuta: ${fazione}`)
    const note = new Set(this.catalogo.attitudini.map((a) => a.id))
    for (const a of attitudini) if (!note.has(a)) throw new Error(`Attitudine sconosciuta: ${a}`)
    if (!attitudini.length) throw new Error('Almeno un\'attitudine')
    return this.giornale.scrivi({ genere: ATTITUDINE, chi: [fazione], quando, origine, da: this.firma, dati: { attitudini: attitudini.join('|') } })
  }

  /** Ricchezza o forza di una fazione, 0-100: dai patrimoni se ci sono (i fatti «risorsa» li leggono loro), altrimenti una partenza dal seme (20-60) più gli spostamenti scritti. */
  risorsa(fazione: string, r: Risorsa): number {
    if (this.fonte) return tieniIn(this.fonte(fazione, r))
    const k = `${fazione}|${r}`
    const m = this.memo.get(k)
    if (m !== undefined) return m
    let v = 20 + (figlio(this.seme, `risorse/${fazione}/${r}`) % 41)
    for (const f of this.risorse.get(fazione) ?? []) v = typeof f.dati[`${r}Valore`] === 'number' ? (f.dati[`${r}Valore`] as number) : tieniIn(v + num(f.dati[r], 0))
    this.memo.set(k, v)
    return v
  }
  /** Il master fissa una risorsa (Mano del master). */
  fissa(fazione: string, r: Risorsa, valore: number, quando: number): Fatto {
    if (!this.politica.fazione(fazione)) throw new Error(`Fazione sconosciuta: ${fazione}`)
    return this.giornale.scrivi({ genere: RISORSA, chi: [fazione], quando, origine: 'master', da: this.firma, dati: { [`${r}Valore`]: tieniIn(valore) } })
  }

  // ---------- la settimana ----------

  /**
   * Il giro della settimana (Nico 17/12: una mossa a settimana per fazione attiva). Una fazione è attiva se ha un capo
   * vivo. Chiamarlo più volte nella stessa settimana non fa niente; spento (profilo Fermo) non fa niente. Tutto nasce dal
   * fatto della settimana: annullato quello, si annullano le mosse e i loro effetti, e la settimana non si rifà.
   */
  settimana(adesso: number): { settimana: number; mosse: number; proposte: number } | null {
    const v = this.politica.regoleDi('')
    if (v.acceso === false || v['mosse.acceso'] === false) return null
    const giorni = Math.max(1, Math.round(this.regola('giorni', 7)))
    const n = Math.floor(adesso / (giorni * GIORNO))
    const giro = this.giroDi(n, adesso)
    if (!giro) return null
    // a rotazione (di base): ogni fazione ha il suo giorno della settimana, dal seme, così il lavoro si spalma sui giorni
    const oggi = Math.floor(adesso / GIORNO) - n * giorni
    // una volta al giorno basta: chi diventa attivo a metà giornata muove dal giorno dopo
    if (oggi === giro.giorno && !giro.nuovo) return null
    giro.giorno = oggi
    const rotazione = v['mosse.rotazione'] !== false
    const vivo = (p: string) => this.gv?.vivo(p) ?? true
    const attive = this.politica.fazioni().filter((f) => { const c = this.politica.capo(f.codice); return c && vivo(c.persona) })
    const tocca = attive.filter((f) => !giro.fatte.has(f.codice) && (!rotazione || figlio(this.seme, `turno/${f.codice}`) % giorni <= oggi))
    if (!tocca.length && !giro.nuovo) return null
    giro.nuovo = false
    const K = giro.K
    const stime = new Map<string, Map<string, number>>()
    const stima = (da: string, verso: string) => {
      const m = stime.get(da) ?? stime.set(da, new Map()).get(da)!
      if (!m.has(verso)) m.set(verso, this.politica.stimaVerso(da, verso, adesso).punti)
      return m.get(verso)!
    }
    let mosse = 0, proposte = 0
    for (const f of tocca) {
      giro.fatte.add(f.codice)
      const d = dado(figlio(this.seme, `mossa/${n}/${f.codice}`))
      const scelta = this.scegli(f.codice, attive.map((x) => x.codice), stima, d, adesso)
      if (!scelta) continue
      if (scelta.mossa.grossa) {
        this.giornale.scrivi({ genere: PROPOSTA, chi: [f.codice], a: scelta.bersaglio ? [scelta.bersaglio] : [], dove: scelta.area ?? undefined, quando: adesso, segreto: true, origine: 'motore', da: this.firma,
          dati: { mossa: scelta.mossa.id, probabilita: scelta.p, spunto: scelta.spunto, per: K } })
        proposte++
      } else { this.esegui(f.codice, scelta.mossa, scelta.bersaglio, scelta.area, scelta.p, adesso, K, 'motore', d.numero()); mosse++ }
    }
    return { settimana: n, mosse, proposte }
  }

  /**
   * La settimana n: il suo fatto (scritto alla prima chiamata della settimana) e le fazioni che hanno già mosso. Dopo un
   * riavvio si rilegge dal giornale. Una settimana passata o annullata non si rifà (null).
   */
  private giro: { n: number; K: string; fatte: Set<string>; nuovo: boolean; giorno: number; chiuso: boolean } | null = null
  private giroDi(n: number, adesso: number): { n: number; K: string; fatte: Set<string>; nuovo: boolean; giorno: number; chiuso: boolean } | null {
    if (this.giro?.n === n) return this.giro.chiuso ? null : this.giro
    if (n < this.ultima) return null
    if (n === this.ultima) {
      const k = this.giornale.leggi({ generi: [SETTIMANA], annullati: true, limite: 5 }).find((f) => num(f.dati.settimana, -1) === n)
      if (!k || k.annullato) return null
      const fatte = new Set(this.giornale.leggi({ generi: [MOSSA, PROPOSTA], annullati: true, dal: k.quando, limite: 10_000 }).filter((f) => f.dati.per === k.codice).map((f) => f.chi[0]))
      return (this.giro = { n, K: k.codice, fatte, nuovo: false, giorno: -1, chiuso: false })
    }
    const K = this.giornale.scrivi({ genere: SETTIMANA, chi: [this.firma], quando: adesso, origine: 'motore', da: this.firma, dati: { settimana: n } }).codice
    return (this.giro = { n, K, fatte: new Set(), nuovo: true, giorno: -1, chiuso: false })
  }

  /** Sceglie la mossa: pesata dalle attitudini (le grosse solo se la fazione ha l'attitudine), coi requisiti e un bersaglio. */
  private scegli(fz: string, attive: string[], stima: (da: string, verso: string) => number, d: ReturnType<typeof dado>, adesso: number) {
    const mie = new Set(this.attitudini(fz))
    const aree = this.aree()
    const presenti = aree.filter((a) => this.inf.valore(fz, a) > 0)
    const altre = attive.filter((x) => x !== fz)
    const ordinate = [...altre].sort((a, b) => stima(fz, a) - stima(fz, b) || (a < b ? -1 : 1))
    const rivale = ordinate[0] ?? null, amico = ordinate.at(-1) ?? null
    const voci: { mossa: Mossa; peso: number }[] = []
    for (const m of this.catalogo.mosse) {
      const affine = m.attitudini.some((a) => mie.has(a))
      if (m.grossa && !affine) continue
      if (m.richiede && Object.entries(m.richiede).some(([r, x]) => this.risorsa(fz, r as Risorsa) < (x ?? 0))) continue
      voci.push({ mossa: m, peso: affine ? 4 : 0.5 })
    }
    for (let prova = 0; prova < 6 && voci.length; prova++) {
      const i = voci.indexOf(d.scegli(voci, voci.map((v) => v.peso)))
      const m = voci[i].mossa
      voci.splice(i, 1)
      // l'area: dove la fazione c'è ma non comanda, altrimenti dove c'è, altrimenti una qualunque
      const libere = presenti.filter((a) => !this.inf.controlla(fz, a))
      const area = (libere.length ? d.scegli(libere) : presenti.length ? d.scegli(presenti) : aree.length ? d.scegli(aree) : null)
      let bersaglio: string | null = null
      switch (m.bersaglio) {
        case 'se': break
        case 'area': if (!area) continue; break
        case 'rivale': bersaglio = rivale; break
        case 'nemico': bersaglio = rivale && stima(fz, rivale) <= -20 ? rivale : null; break
        case 'alleato': bersaglio = amico && stima(fz, amico) >= 20 ? amico : null; break
        case 'amico': bersaglio = amico && stima(fz, amico) > -20 ? amico : null; break
        case 'governo': { const g = area ? this.gv?.governo(area)?.fazione : null; bersaglio = g && g !== fz ? g : null; break }
        case 'capo-rivale': { const c = rivale ? this.politica.capo(rivale)?.persona : null; bersaglio = c && (this.gv?.vivo(c) ?? true) ? c : null; break }
      }
      if (m.bersaglio !== 'se' && m.bersaglio !== 'area' && !bersaglio) continue
      const p = this.probabilita(fz, m, bersaglio, area)
      const nomeBersaglio = bersaglio ? (this.politica.fazione(bersaglio)?.nome ?? bersaglio) : ''
      const spunto = m.spunto.replace('{fazione}', this.politica.fazione(fz)?.nome ?? fz).replace('{bersaglio}', m.bersaglio === 'capo-rivale' && rivale ? (this.politica.fazione(rivale)?.nome ?? rivale) : nomeBersaglio).replace('{area}', area ?? '')
      void adesso
      return { mossa: m, bersaglio, area, p, spunto }
    }
    return null
  }

  /** La probabilità di riuscita: quella della mossa, spostata dalla differenza di risorse (o di influenza) col bersaglio. */
  probabilita(fz: string, m: Mossa, bersaglio: string | null, area: string | null): number {
    const fzB = bersaglio && this.politica.fazione(bersaglio) ? bersaglio : bersaglio ? (this.politica.fazioniDi(bersaglio).find((x) => x.rango === 'capo')?.fazione ?? null) : null
    const mio = m.usa === 'influenza' ? (area ? this.inf.valore(fz, area) : 0) : this.risorsa(fz, m.usa)
    const suo = m.usa === 'influenza' ? (area && fzB ? this.inf.valore(fzB, area) : 50) : fzB ? this.risorsa(fzB, m.usa) : 50
    return Math.round(Math.max(0.1, Math.min(0.9, m.riuscita + (mio - suo) / 200)) * 100) / 100
  }

  /** Fa la mossa: il fatto della mossa, poi gli effetti, tutti nati da lei. */
  private esegui(fz: string, m: Mossa, bersaglio: string | null, area: string | null, p: number, quando: number, per: string, origine: Origine, tiro: number): Fatto {
    const imp = Math.max(0, this.regola('impatto', 1))
    const riuscita = tiro < p
    const scoperta = !riuscita && m.segreta && tiro - p < (1 - p) * this.regola('scoperta', 0.5)
    const esito = riuscita ? 'riuscita' : scoperta ? 'scoperta' : 'fallita'
    const fzB = bersaglio && this.politica.fazione(bersaglio) ? bersaglio : null
    const spunto = m.spunto.replace('{fazione}', this.politica.fazione(fz)?.nome ?? fz).replace('{bersaglio}', fzB ? this.politica.fazione(fzB)!.nome : bersaglio ?? '').replace('{area}', area ?? '')
    const mossa = this.giornale.scrivi({ genere: MOSSA, chi: [fz], a: bersaglio ? [bersaglio] : [], dove: area ?? undefined, quando, segreto: m.segreta && esito !== 'scoperta', origine, da: this.firma,
      dati: { mossa: m.id, esito, probabilita: p, spunto, per } })
    const M = mossa.codice
    const e = m.effetti
    const nuovi: FattoNuovo[] = []
    const risorse = (chi: string, r: Partial<Record<Risorsa, number>>) => {
      const dati: Record<string, string | number> = { per: M }
      for (const [k, x] of Object.entries(r)) if (x) dati[k] = Math.round(x * imp) || Math.sign(x)
      if (Object.keys(dati).length > 1) nuovi.push({ genere: RISORSA, chi: [chi], quando, segreto: m.segreta, origine, da: this.firma, dati })
    }
    // la persona (o la fazione) che subisce il fatto fra fazioni: la fazione bersaglio, o il capo-bersaglio
    const subisce = bersaglio
    if (riuscita) {
      risorse(fz, { ricchezza: e.ricchezza, forza: e.forza })
      if (fzB) risorse(fzB, { ricchezza: e.ricchezzaBersaglio, forza: e.forzaBersaglio })
      if (e.fatto && subisce) nuovi.push({ genere: e.fatto, chi: [fz], a: [subisce], quando, segreto: m.segreta, origine, da: this.firma, dati: { mossa: m.id, per: M } })
      if (e.morte && bersaglio && !fzB) nuovi.push({ genere: 'morte', chi: [bersaglio], quando, origine, da: this.firma, dati: { mossa: m.id, per: M } })
    } else {
      // fallita: costa un po' di quello che ha usato; scoperta, il bersaglio sa chi è stato
      if (m.usa !== 'influenza') risorse(fz, { [m.usa]: -2 })
      const g = e.fattoSeScoperta ?? e.fatto
      if (scoperta && g && subisce) nuovi.push({ genere: g, chi: [fz], a: [subisce], quando, segreto: false, origine, da: this.firma, dati: { mossa: m.id, scoperta: true, per: M } })
    }
    if (nuovi.length) this.giornale.scriviTanti(nuovi)
    if (riuscita && area) {
      if (e.influenza) this.inf.sposta(fz, area, Math.round(e.influenza * imp) || Math.sign(e.influenza), quando, { origine, motivo: m.nome, per: M, segreto: m.segreta })
      if (e.influenzaBersaglio && fzB && this.inf.valore(fzB, area) > 0) this.inf.sposta(fzB, area, Math.round(e.influenzaBersaglio * imp) || Math.sign(e.influenzaBersaglio), quando, { origine, motivo: m.nome, per: M, segreto: m.segreta })
    }
    return mossa
  }

  // ---------- proposte (card del master) ----------

  proposte(): PropostaMossa[] {
    return [...this.aperte.values()].sort((a, b) => Number(a.codice.slice(3)) - Number(b.codice.slice(3))).map((f) => ({
      codice: f.codice, fazione: f.chi[0], mossa: String(f.dati.mossa), nome: this.perId.get(String(f.dati.mossa))?.nome ?? String(f.dati.mossa),
      bersaglio: f.a[0] ?? null, area: f.dove, probabilita: num(f.dati.probabilita, 0), spunto: String(f.dati.spunto ?? ''), quando: f.quando,
    }))
  }

  /** Il master lascia fare la mossa grossa: il dado (della proposta) dice com'è andata. */
  conferma(proposta: string, quando: number): Fatto {
    const f = this.aperte.get(proposta)
    if (!f) throw new Error(`Proposta inesistente o già decisa: ${proposta}`)
    const m = this.perId.get(String(f.dati.mossa))
    if (!m) throw new Error(`Mossa sconosciuta: ${f.dati.mossa}`)
    const esito = this.giornale.scrivi({ genere: ESITO, chi: [f.chi[0]], quando, origine: 'master', da: this.firma, dati: { proposta, esito: 'confermata', per: proposta } })
    const bersaglio = f.a[0] ?? null
    // il capo-bersaglio può essere morto nel frattempo: la mossa fallisce da sola
    const vivo = !bersaglio || this.politica.fazione(bersaglio) || (this.gv?.vivo(bersaglio) ?? true)
    const tiro = dado(impronta(`${this.seme}/${proposta}`)).numero()
    return this.esegui(f.chi[0], m, bersaglio, f.dove, vivo ? num(f.dati.probabilita, 0) : 0, quando, esito.codice, 'master', vivo ? tiro : 1)
  }

  /** Il master non la vuole: la mossa non si fa. */
  scarta(proposta: string, quando: number): Fatto {
    const f = this.aperte.get(proposta)
    if (!f) throw new Error(`Proposta inesistente o già decisa: ${proposta}`)
    return this.giornale.scrivi({ genere: ESITO, chi: [f.chi[0]], quando, origine: 'master', da: this.firma, dati: { proposta, esito: 'scartata', per: proposta } })
  }

  // ---------- leggere ----------

  /** Le mosse fatte dal minuto «dal» (gli spunti per il master, che vede tutto). */
  fatte(dal = 0): MossaFatta[] {
    return this.giornale.leggi({ generi: [MOSSA], dal, limite: 10_000 }).reverse().map((f) => ({
      codice: f.codice, fazione: f.chi[0], mossa: String(f.dati.mossa), esito: f.dati.esito as MossaFatta['esito'], bersaglio: f.a[0] ?? null, area: f.dove,
      segreta: f.segreto, spunto: String(f.dati.spunto ?? ''), quando: f.quando,
    }))
  }

  // ---------- giornale ----------

  private nasce(causa: string, figlio_: string): void { (this.nati.get(causa) ?? this.nati.set(causa, []).get(causa)!).push(figlio_) }

  private tieni(f: Fatto): void {
    if (f.annullato) return
    if (typeof f.dati.per === 'string') this.nasce(f.dati.per, f.codice)
    if (f.genere === RISORSA) { (this.risorse.get(f.chi[0]) ?? this.risorse.set(f.chi[0], []).get(f.chi[0])!).push(f); this.memo.clear() }
    else if (f.genere === ATTITUDINE) (this.attitudiniScritte.get(f.chi[0]) ?? this.attitudiniScritte.set(f.chi[0], []).get(f.chi[0])!).push(f)
    else if (f.genere === SETTIMANA) this.ultima = Math.max(this.ultima, num(f.dati.settimana, -1))
    else if (f.genere === PROPOSTA) this.aperte.set(f.codice, f)
    else if (f.genere === ESITO) this.aperte.delete(String(f.dati.proposta))
  }

  private togli(f: Fatto): void {
    const via = (m: Map<string, Fatto[]>) => { const l = m.get(f.chi[0]); if (l) m.set(f.chi[0], l.filter((x) => x.codice !== f.codice)) }
    if (f.genere === RISORSA) { via(this.risorse); this.memo.clear() }
    else if (f.genere === ATTITUDINE) via(this.attitudiniScritte)
    else if (f.genere === PROPOSTA) this.aperte.delete(f.codice)
    else if (f.genere === ESITO) { const p = this.giornale.fatto(String(f.dati.proposta)); if (p && !p.annullato) this.aperte.set(p.codice, p) }
    // una settimana annullata non si rifà (darebbe le stesse mosse): l'ultima resta quella
  }

  private alFatto(f: Fatto, cosa: 'scritto' | 'annullato'): void {
    if (cosa === 'annullato') {
      if (this.giro && f.codice === this.giro.K) this.giro.chiuso = true
      if (PROPRI.includes(f.genere)) this.togli(f)
      const figli = this.nati.get(f.codice) ?? []
      this.nati.delete(f.codice)
      for (const c of [...figli].reverse()) if (!this.giornale.fatto(c)?.annullato) this.giornale.annulla(c, `annullato ${f.codice}`)
      return
    }
    if (PROPRI.includes(f.genere)) this.tieni(f)
    else if (f.da === this.firma && typeof f.dati.per === 'string') this.nasce(f.dati.per, f.codice)
  }
}
