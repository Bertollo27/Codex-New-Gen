// LE CASATE E LE GENEALOGIE DEL MOTORE POLITICO (capannone, tappa 3; regole decise da Nico il 17/12/2026 in SCHEDA.md).
// Una casata è una fazione (tipo dal pacchetto) con in più un fatto «casata»: rilievo, titolo, feudo, motto, colori e la
// regola della linea. Le casate di un'area si prendono prima da storia e lore, poi il seme genera quelle che mancano e
// riempie le voci vuote. L'albero sta sul giornale: un fatto «genealogia» per persona (viva o avo storico) e i legami di
// famiglia (genitore, coniuge), gli stessi che il motore delle relazioni pesa a metà. Gli avi sono 3 generazioni per le
// maggiori e 1 per le minori; più su si generano quando il master apre un avo, sempre uguali dal seme. Il titolo della
// casata lo tiene il suo capo; alla sua morte passa al primo vivo della linea. I matrimoni fra casate fanno un'alleanza.
// Annullare il fatto «casata» annulla tutta la generazione. Le casate vivono (tappa 3b): una volta per stagione nascite,
// morti di vecchiaia e matrimoni combinati; i piccoli partono da soli, morte del capo e matrimoni restano proposte.

import type { Fatto, FattoNuovo, Origine } from '../../forme/fatti.ts'
import type { Relazioni } from '../relazioni/relazioni.ts'
import type { AvoNoto, Casata, CasataNota, OrigineCasata, PersonaNota, RangoSociale, RegolaLinea, Ramo, Rilievo, Sesso } from '../../forme/casate.ts'
import type { Giornale } from '../giornale/giornale.ts'
import { LEGAME } from '../relazioni/relazioni.ts'
import { dado, figlio, impronta, type Dado } from '../../banco/seme.ts'
import { FAZIONE, type Politica } from './politica.ts'

export const CASATA = 'casata'
export const GENEALOGIA = 'genealogia'
export const MATRIMONIO = 'matrimonio'
export const TITOLO = 'titolo'
export const STAGIONE = 'casate-stagione'
export const PROPOSTA = 'casata-proposta'
export const ESITO = 'casata-esito'
const FAMIGLIA = 'famiglia'
const ALLEANZA = 'alleanza'
const PROPRI = [CASATA, GENEALOGIA, MATRIMONIO, TITOLO, STAGIONE, PROPOSTA, ESITO]
const GIORNO = 1440
const LINEE: readonly RegolaLinea[] = ['assoluta', 'maschile', 'femminile']
const ADULTO = 16
const num = (v: unknown, d: number) => (typeof v === 'number' && Number.isFinite(v) ? v : d)

/**
 * Le parole che il programma non conosce: le dà il pacchetto gioco (titoli dal più alto, nomi…). Quelle di base sono
 * neutre, solo per non restare a mani vuote.
 */
export interface ParoleCasate {
  /** Il tipo di fazione delle casate. */
  tipo?: string
  /** I titoli nobiliari, dal più alto al più basso. */
  titoli?: string[]
  nomiCasata?: string[]
  nomi?: { m: string[]; f: string[] }
  motti?: string[]
  colori?: string[]
  imprese?: string[]
  macchie?: string[]
}
const BASE: Required<ParoleCasate> = {
  tipo: 'casata',
  titoli: ['titolo alto', 'titolo medio', 'titolo basso'],
  nomiCasata: [],
  nomi: { m: [], f: [] },
  motti: ['Fedeli fino alla fine', 'La terra prima di tutto', 'Non dimentichiamo', 'Col sangue e con la parola', 'Lenti ma saldi'],
  colori: ['oro', 'argento', 'rosso', 'azzurro', 'verde', 'nero', 'porpora'],
  imprese: ['difese il feudo in un assedio', 'fondò la casata', 'ottenne il titolo', 'arricchì la casata coi commerci', 'vinse una guerra'],
  macchie: ['tradì il suo signore', 'perse metà delle terre', 'fu sospettato di un omicidio', 'ripudiò la moglie', 'si indebitò con gli usurai'],
}

export interface OpzioniCasate {
  /** Il seme della campagna: avi, nomi e voci mancanti vengono sempre uguali. */
  seme: number
  parole?: ParoleCasate
  /** L'anno della campagna di un momento (calendario del pacchetto). Di base anni di 365 giorni dall'inizio. */
  annoDi?: (quando: number) => number
  /** Il rango sociale più alto che le cariche tenute danno a una persona (dai governi). Di base 0. */
  rangoCariche?: (persona: string) => number
  /** Il motore delle relazioni: i tratti che passano di genitore in figlio (casate vive). Senza, non passano. */
  relazioni?: Relazioni
  da?: string
}

/** Cosa serve alle casate vive dal resto del mondo, a ogni stagione. */
export interface MondoVivo {
  /** Se una persona è viva (dai governi). */
  vivo: (persona: string) => boolean
  /** Fa nascere una persona nell'anagrafe e ne dà il codice (la chiave è fissa: stessa chiave, stessa persona). Senza, niente nascite. */
  nuovaPersona?: (chiave: string, o: { casata: string; sesso: Sesso; anno: number; nome: string | null }) => string
}

/** Una proposta delle casate vive per la card del master (solo i cambi grossi). */
export interface PropostaCasata {
  codice: string
  tipo: 'morte' | 'matrimonio'
  casata: string
  persone: string[]
  perche: string
  quando: number
}

/** Una persona che la generazione mette nell'albero: nota o tirata dal seme. */
interface Vivo { codice: string; sesso: Sesso; anno: number; nome: string | null; genitori: string[]; coniuge: string | null }

export class Casate {
  readonly giornale: Giornale
  readonly politica: Politica
  private seme: number
  private p: Required<ParoleCasate>
  private annoDi: (quando: number) => number
  private rangoCariche: (persona: string) => number
  private firma: string
  private tutte = new Map<string, Casata>()
  private rami = new Map<string, Ramo>()
  private titoli = new Map<string, Fatto[]>()
  private matrimoni = new Map<string, Fatto>()
  /** fatto causa → fatti nati da lui (si annullano con lui) */
  private nati = new Map<string, string[]>()
  private sporco = false
  private ultimaStagione = -1
  private aperte = new Map<string, Fatto>()
  private relazioni: Relazioni | null
  private smetti: () => void

  constructor(politica: Politica, o: OpzioniCasate) {
    this.politica = politica
    this.giornale = politica.giornale
    this.seme = o.seme >>> 0
    this.p = { ...BASE, ...(o.parole ?? {}), nomi: { m: o.parole?.nomi?.m ?? [], f: o.parole?.nomi?.f ?? [] } }
    this.annoDi = o.annoDi ?? ((q) => Math.floor(q / (1440 * 365)))
    this.rangoCariche = o.rangoCariche ?? (() => 0)
    this.firma = o.da ?? 'politica-casate'
    this.relazioni = o.relazioni ?? null
    this.rileggi()
    this.smetti = this.giornale.ascolta(this.firma, '*', (f, cosa) => this.alFatto(f, cosa))
  }

  chiudi(): void { this.smetti() }

  private regola(k: string, d: number): number { return num(this.politica.regoleDi('')[`casate.${k}`], d) }

  // ---------- generare ----------

  /**
   * Le casate di un'area alla nascita del mondo. Prima quelle di storia e lore (in quest'ordine), poi il seme fa le altre
   * con le famiglie vive che il mondo offre, finché il numero per gli abitanti è pieno. Ogni voce mancante la mette il
   * seme. Se l'area ha già le sue casate non rifà niente.
   */
  genera(area: string, o: { abitanti: number; quando?: number; note?: CasataNota[]; famiglie?: PersonaNota[][]; fattore?: number; sede?: string; origine?: Origine }): Casata[] {
    const gia = this.casate(area)
    if (gia.length) return gia
    const quando = o.quando ?? 0, origine = o.origine ?? 'motore'
    const note = [...(o.note ?? [])].sort((a, b) => (a.origine === b.origine ? 0 : a.origine === 'storia' ? -1 : 1))
    const per = Math.max(1, this.regola('abitanti', 250))
    const quante = Math.max(note.length, Math.ceil((Math.max(0, o.abitanti) / per) * (o.fattore ?? 1)))
    const maggiori = Math.ceil(quante * Math.min(1, Math.max(0, this.regola('maggiori', 0.34))))
    const occupati = new Set([...this.rami.values()].filter((r) => r.casata).map((r) => r.persona))
    const famiglie = (o.famiglie ?? []).filter((f) => f.length && !f.some((x) => occupati.has(x.codice)))
    const fatte: Casata[] = []
    const nomiUsati = new Set([...this.tutte.values()].map((c) => c.nome))
    for (let i = 0; i < quante; i++) {
      const nota = note[i] ?? null
      const persone = nota?.persone?.length ? nota.persone : nota ? [] : famiglie.shift()
      if (!nota && !persone?.length) break // il mondo non offre altre famiglie
      fatte.push(this.una(area, i, i < maggiori ? 'maggiore' : 'minore', nota, persone ?? [], quando, origine, nomiUsati, o.sede))
    }
    return fatte
  }

  private una(area: string, i: number, rilievoSeme: Rilievo, nota: CasataNota | null, note: PersonaNota[], quando: number, origine: Origine, nomiUsati: Set<string>, sede?: string): Casata {
    const d = dado(figlio(this.seme, `casata/${area}/${i}`))
    const codice = nota?.codice ?? `FZ-CS-${impronta(`${this.seme}/${area}/${i}`).toString(36)}`
    const rilievo = nota?.rilievo ?? rilievoSeme
    const nome = nota?.nome?.trim() || this.nomeCasata(d, i, nomiUsati)
    nomiUsati.add(nome)
    const t = this.p.titoli
    const meta = Math.ceil(t.length / 2)
    const titolo = nota?.titolo?.trim() || (t.length ? d.scegli(rilievo === 'maggiore' ? t.slice(0, meta) : t.slice(Math.floor(t.length / 2))) : this.p.tipo)
    const motto = nota?.motto?.trim() || d.scegli(this.p.motti)
    const c1 = d.scegli(this.p.colori), c2 = d.scegli(this.p.colori.filter((c) => c !== c1).length ? this.p.colori.filter((c) => c !== c1) : this.p.colori)
    const colori = nota?.colori?.trim() || `${c1} e ${c2}`
    const linea = nota?.linea ?? this.lineaBase()
    if (!LINEE.includes(linea)) throw new Error(`Regola di linea sconosciuta: ${linea}`)
    const orig: OrigineCasata = nota?.origine ?? 'seme'
    const dati: Record<string, string | number> = { rilievo, titolo: titolo.slice(0, 60), motto: motto.slice(0, 120), colori: colori.slice(0, 80), linea, origine: orig }
    if (nota?.feudo) dati.feudo = nota.feudo
    const radice = this.giornale.scrivi({ genere: CASATA, chi: [codice], dove: area, quando, origine, da: this.firma, dati })
    const K = radice.codice
    this.giornale.scrivi(this.politica.fattoFazione({ codice, nome, tipo: this.p.tipo, sede }, quando, origine, K))

    // i vivi: quelli noti, con sesso, anno e parentele tirati dal seme dove mancano
    const adesso = this.annoDi(quando)
    const vivi: Vivo[] = note.map((x) => {
      const dp = dado(figlio(this.seme, `persona/${x.codice}`))
      return { codice: x.codice, sesso: x.sesso ?? (dp.numero() < 0.5 ? 'm' : 'f'), anno: x.anno ?? adesso - dp.intero(1, 70), nome: x.nome ?? null, genitori: [...(x.genitori ?? [])], coniuge: x.coniuge ?? null }
    })
    const capo = this.sceltaCapo(vivi, linea, nota?.capo)
    const nuovi: FattoNuovo[] = []
    if (capo) this.parentele(vivi, capo)
    const dentro = new Set(vivi.map((v) => v.codice))
    for (const v of vivi) nuovi.push(this.fattoGenealogia(v.codice, codice, quando, origine, K, { anno: v.anno, sesso: v.sesso, nome: v.nome, storico: false }))
    for (const v of vivi) {
      if (v.coniuge && dentro.has(v.coniuge) && v.codice < v.coniuge) nuovi.push(this.legame(v.codice, v.coniuge, 'coniuge', quando, origine, K))
      for (const g of v.genitori) if (dentro.has(g)) nuovi.push(this.legame(g, v.codice, 'genitore', quando, origine, K))
    }

    // gli avi: la linea del capo all'indietro (3 generazioni per le maggiori, 1 per le minori), coi rami cadetti
    if (capo) {
      const generazioni = Math.max(0, Math.round(this.regola(`generazioni.${rilievo}`, rilievo === 'maggiore' ? 3 : 1)))
      const avi = [...(nota?.avi ?? [])]
      const fratelli = vivi.filter((v) => v !== capo && !v.genitori.length && v.codice !== capo.coniuge && !vivi.some((x) => x.genitori.includes(v.codice)) && Math.abs(v.anno - capo.anno) < 25)
      const radiceAlbero = { codice: capo.codice, anno: capo.anno }
      let figlioDi = radiceAlbero
      const figliDi = [capo.codice, ...fratelli.map((f) => f.codice)]
      const anniFigli = [capo.anno, ...fratelli.map((f) => f.anno)]
      for (let gen = 1; gen <= generazioni; gen++) {
        const dg = dado(figlio(this.seme, `avi/${codice}/${gen}`))
        const coppia = this.coppiaDiAvi(codice, figlioDi.codice, Math.min(...anniFigli), adesso, linea, titolo, avi, dg)
        for (const a of coppia.avi) nuovi.push(this.fattoGenealogia(a.codice, a.inCasata ? codice : null, quando, origine, K, a.dati))
        nuovi.push(this.legame(coppia.avi[0].codice, coppia.avi[1].codice, 'coniuge', quando, origine, K))
        for (const a of coppia.avi) for (const f of figliDi) nuovi.push(this.legame(a.codice, f, 'genitore', quando, origine, K))
        // un ramo cadetto: un fratello dell'avo della linea, con la sua discendenza storica (solo le maggiori)
        const linea0 = coppia.avi.find((a) => a.inCasata)!
        if (gen === 2 && rilievo === 'maggiore' && dg.numero() < this.regola('cadetti', 0.5)) {
          const cadetto = this.avoNuovo(codice, `${figlioDi.codice}/cadetto`, dg.numero() < 0.5 ? 'm' : 'f', 0, adesso, null, dg, null, Math.max(...coppia.avi.map((a) => a.dati.anno)) + dg.intero(18, 40))
          nuovi.push(this.fattoGenealogia(cadetto.codice, codice, quando, origine, K, cadetto.dati))
          for (const a of coppia.avi) nuovi.push(this.legame(a.codice, cadetto.codice, 'genitore', quando, origine, K))
        }
        figliDi.length = 0; anniFigli.length = 0
        figliDi.push(linea0.codice); anniFigli.push(linea0.dati.anno)
        figlioDi = { codice: linea0.codice, anno: linea0.dati.anno }
      }
    }
    this.giornale.scriviTanti(nuovi)

    // i ranghi: il capo, poi coniuge e figli adulti dignitari, gli altri membri
    if (capo) {
      this.politica.entra(capo.codice, codice, 'capo', quando, origine, K)
      for (const v of vivi) {
        if (v === capo) continue
        const rango = v.codice === capo.coniuge || (adesso - v.anno >= ADULTO && v.genitori.includes(capo.codice)) ? 'dignitario' : 'membro'
        this.politica.entra(v.codice, codice, rango, quando, origine, K)
      }
    }
    return this.tutte.get(codice)!
  }

  private nomeCasata(d: Dado, i: number, usati: Set<string>): string {
    const liberi = this.p.nomiCasata.filter((n) => !usati.has(n))
    return liberi.length ? d.scegli(liberi) : `Casata ${i + 1}`
  }
  private lineaBase(): RegolaLinea {
    const v = this.politica.regoleDi('')['casate.linea']
    return LINEE.includes(v as RegolaLinea) ? (v as RegolaLinea) : 'maschile'
  }

  /** Il capo: quello indicato, altrimenti il più anziano del sesso che la linea preferisce (se c'è un adulto), poi il più anziano. */
  private sceltaCapo(vivi: Vivo[], linea: RegolaLinea, indicato?: string): Vivo | null {
    if (!vivi.length) return null
    if (indicato) {
      const c = vivi.find((v) => v.codice === indicato)
      if (!c) throw new Error(`Il capo ${indicato} non è fra le persone della casata`)
      return c
    }
    const ordine = [...vivi].sort((a, b) => a.anno - b.anno || (a.codice < b.codice ? -1 : 1))
    const pref = linea === 'maschile' ? 'm' : linea === 'femminile' ? 'f' : null
    return (pref && ordine.find((v) => v.sesso === pref && this.annoDi(0) - v.anno >= ADULTO)) || ordine[0]
  }

  /** Le parentele che storia e lore non dicono, dalle età: il coniuge del capo e i suoi figli. */
  private parentele(vivi: Vivo[], capo: Vivo): void {
    const note = vivi.some((v) => v.genitori.length || v.coniuge)
    if (note) {
      for (const v of vivi) if (v.coniuge) { const c = vivi.find((x) => x.codice === v.coniuge); if (c && !c.coniuge) c.coniuge = v.codice }
      return
    }
    const coniuge = vivi.filter((v) => v !== capo && v.sesso !== capo.sesso && Math.abs(v.anno - capo.anno) <= 15).sort((a, b) => Math.abs(a.anno - capo.anno) - Math.abs(b.anno - capo.anno) || (a.codice < b.codice ? -1 : 1))[0]
    if (coniuge) { capo.coniuge = coniuge.codice; coniuge.coniuge = capo.codice }
    for (const v of vivi) {
      if (v === capo || v === coniuge) continue
      if (v.anno - capo.anno >= 16 && (!coniuge || v.anno - coniuge.anno >= 16)) v.genitori = coniuge ? [capo.codice, coniuge.codice] : [capo.codice]
    }
  }

  /** I due genitori di una persona dell'albero: quelli noti da storia e lore, gli altri dal seme. Il primo è della casata. */
  private coppiaDiAvi(casata: string, di: string, annoFiglio: number, adesso: number, linea: RegolaLinea, titolo: string, noti: AvoNoto[], d: Dado) {
    const sangue: Sesso = linea === 'femminile' ? 'f' : 'm'
    const out: { codice: string; inCasata: boolean; dati: DatiAvo }[] = []
    for (const sesso of [sangue, sangue === 'm' ? 'f' : 'm'] as Sesso[]) {
      const inCasata = sesso === sangue
      const i = noti.findIndex((a) => a.figlio === di && (a.sesso ?? sesso) === sesso)
      const noto = i >= 0 ? noti.splice(i, 1)[0] : null
      const a = this.avoNuovo(casata, `${di}/${sesso}`, sesso, annoFiglio, adesso, noto, d, inCasata ? titolo : null)
      // un avo noto può essere genitore di un altro avo noto (per nome): il suo codice sostituisce il nome
      if (noto) for (const x of noti) if (x.figlio === noto.nome) x.figlio = a.codice
      out.push({ codice: a.codice, inCasata, dati: a.dati })
    }
    return { avi: out }
  }

  /** Un avo storico: genitore di chi è nato in annoFiglio, oppure (natoFisso) un figlio di avi, per i rami cadetti. */
  private avoNuovo(casata: string, chiave: string, sesso: Sesso, annoFiglio: number, adesso: number, noto: AvoNoto | null, d: Dado, titolo: string | null = null, natoFisso?: number) {
    const codice = `AV-${impronta(`${this.seme}/${casata}/${chiave}`).toString(36)}`
    const nato = noto?.nato ?? natoFisso ?? annoFiglio - d.intero(18, 40)
    const hi = Math.min(adesso - 1, nato + 85), lo = Math.min(hi, Math.max(natoFisso ?? annoFiglio, nato + 18))
    const morto = noto?.morto ?? d.intero(lo, hi)
    const nomi = this.p.nomi[sesso]
    const dati: DatiAvo = { anno: nato, sesso, nome: noto?.nome ?? (nomi.length ? d.scegli(nomi) : null), storico: true, morto }
    const t = noto?.titolo ?? titolo
    if (t) dati.titolo = t
    const impresa = noto?.impresa ?? (d.numero() < this.regola('imprese', 0.3) ? d.scegli(this.p.imprese) : null)
    const macchia = noto?.macchia ?? (d.numero() < this.regola('macchie', 0.15) ? d.scegli(this.p.macchie) : null)
    if (impresa) dati.impresa = impresa
    if (macchia) dati.macchia = macchia
    return { codice, dati }
  }

  /**
   * Il master apre un avo in cima all'albero: nascono i suoi genitori, sempre uguali dal seme (Nico 17/12 domanda 4).
   * Restituisce i codici dei genitori (anche se c'erano già).
   */
  apriAvo(avo: string, quando = 0): string[] {
    const r = this.rami.get(avo)
    if (!r?.storico) throw new Error(`${avo} non è un avo dell'albero`)
    if (r.genitori.length) return [...r.genitori]
    const c = r.casata ? this.tutte.get(r.casata) : null
    const d = dado(figlio(this.seme, `apri/${avo}`))
    const coppia = this.coppiaDiAvi(r.casata ?? 'senza', avo, r.nato, this.annoDi(quando), c?.linea ?? this.lineaBase(), c?.titolo ?? '', [], d)
    const per = c?.fatto
    const nuovi: FattoNuovo[] = []
    for (const a of coppia.avi) nuovi.push(this.fattoGenealogia(a.codice, a.inCasata && r.casata ? r.casata : null, quando, 'motore', per, a.inCasata && c ? a.dati : { ...a.dati, titolo: undefined }))
    nuovi.push(this.legame(coppia.avi[0].codice, coppia.avi[1].codice, 'coniuge', quando, 'motore', per))
    for (const a of coppia.avi) nuovi.push(this.legame(a.codice, avo, 'genitore', quando, 'motore', per))
    this.giornale.scriviTanti(nuovi)
    return coppia.avi.map((a) => a.codice)
  }

  // ---------- matrimoni e titoli ----------

  /** Due persone si sposano: legame di coniugi e, se sono di casate diverse, alleanza fra le casate. Annullabile. */
  sposa(a: string, b: string, quando: number, origine: Origine = 'motore', per?: string): Fatto {
    if (a === b) throw new Error('Un matrimonio vuole due persone diverse')
    if (this.rami.get(a)?.coniugi.includes(b)) throw new Error(`${a} e ${b} sono già sposati`)
    const ca = this.rami.get(a)?.casata ?? null, cb = this.rami.get(b)?.casata ?? null
    const dati: Record<string, string> = {}
    if (ca) dati.casataA = ca
    if (cb) dati.casataB = cb
    if (per) dati.per = per
    const m = this.giornale.scrivi({ genere: MATRIMONIO, chi: [a], a: [b], quando, origine, da: this.firma, dati })
    const nuovi: FattoNuovo[] = [this.legame(a, b, 'coniuge', quando, origine, m.codice)]
    if (ca && cb && ca !== cb && !this.alleate(ca, cb)) nuovi.push({ genere: LEGAME, chi: [ca], a: [cb], quando, origine, da: this.firma, dati: { tipo: ALLEANZA, per: m.codice } })
    this.giornale.scriviTanti(nuovi)
    return m
  }

  /** Se fra due casate c'è un'alleanza (legame non annullato, in un verso o nell'altro). */
  alleate(a: string, b: string): boolean {
    return this.giornale.leggi({ persona: a, generi: [LEGAME], limite: 10_000 }).some((f) => f.dati.tipo === ALLEANZA && ((f.chi[0] === a && f.a[0] === b) || (f.chi[0] === b && f.a[0] === a)))
  }

  /** Un titolo dato a una persona dalla storia o dal master (fuori dal titolo della casata). */
  concedi(persona: string, titolo: string, quando: number, origine: Origine = 'master'): Fatto {
    if (!titolo.trim()) throw new Error('Un titolo vuole un nome')
    return this.giornale.scrivi({ genere: TITOLO, chi: [persona], quando, origine, da: this.firma, dati: { titolo: titolo.trim().slice(0, 60) } })
  }

  // ---------- casate vive (tappa 3b) ----------

  /**
   * Il giro della stagione (Nico 17/12 domanda 6A): una volta per stagione, per ogni casata, nascite fra le coppie
   * fertili, morti di vecchiaia e matrimoni combinati con un'altra casata, tirati dal seme della stagione. Nascite e morti
   * di chi non è capo partono da sole; la morte del capo e i matrimoni restano proposte per la card (2B). Tutto nasce dal
   * fatto della stagione: annullato quello, si annulla la stagione intera. Chiamarlo più volte nella stessa stagione non
   * fa niente; spento (profilo Fermo) non fa niente.
   */
  stagione(adesso: number, m: MondoVivo): { stagione: number; nati: number; morti: number; proposte: number } | null {
    this.pulisci()
    const v = this.politica.regoleDi('')
    if (v.acceso === false || v['casate.vive.acceso'] === false) return null
    const giorni = Math.max(1, this.regola('vive.stagione', 91))
    const n = Math.floor(adesso / (giorni * GIORNO))
    if (n <= this.ultimaStagione || !this.tutte.size) return null
    const K = this.giornale.scrivi({ genere: STAGIONE, chi: [this.firma], quando: adesso, origine: 'motore', da: this.firma, dati: { stagione: n } }).codice
    const anno = this.annoDi(adesso)
    const eta = (p: string) => anno - (this.rami.get(p)?.nato ?? anno)
    const occupati = new Set([...this.aperte.values()].flatMap((f) => String(f.dati.persone).split('|')))
    const viva = (x: Ramo | undefined): x is Ramo => !!x && !x.storico && m.vivo(x.persona)
    const libero = (r: Ramo) => viva(r) && !r.coniugi.some((c) => viva(this.rami.get(c))) && !occupati.has(r.persona)
    let nati = 0, morti = 0, proposte = 0
    for (const c of this.casate()) {
      const d = dado(figlio(this.seme, `stagione/${n}/${c.codice}`))
      const vivi = [...this.rami.values()].filter((r) => r.casata === c.codice && viva(r)).sort((a, b) => (a.persona < b.persona ? -1 : 1))
      const capo = this.politica.capo(c.codice)?.persona ?? null
      const sangue: Sesso = c.linea === 'femminile' ? 'f' : 'm'
      // nascite: chi porta la linea con un coniuge vivo, se la madre è in età; il figlio è della casata della linea
      if (m.nuovaPersona) for (const r of vivi) {
        const coniuge = r.coniugi.map((x) => this.rami.get(x)).find(viva)
        if (!coniuge) continue
        if (r.sesso !== sangue && coniuge.casata === c.codice) continue // la coppia si conta una volta, da chi porta la linea
        const madre = r.sesso === 'f' ? r : coniuge.sesso === 'f' ? coniuge : null
        if (!madre || eta(r.persona) < ADULTO || eta(coniuge.persona) < ADULTO || eta(madre.persona) < ADULTO || eta(madre.persona) > this.regola('vive.fertile', 45)) continue
        if (d.numero() >= this.regola('vive.nascita', 0.15)) continue
        const sesso: Sesso = d.numero() < 0.5 ? 'm' : 'f'
        const nomi = this.p.nomi[sesso]
        const nome = nomi.length ? d.scegli(nomi) : null
        const nuova = m.nuovaPersona(`${c.codice}/${r.persona}/${n}`, { casata: c.codice, sesso, anno, nome })
        const nuovi: FattoNuovo[] = [this.fattoGenealogia(nuova, c.codice, adesso, 'motore', K, { anno, sesso, nome, storico: false })]
        for (const g of [r.persona, coniuge.persona]) nuovi.push(this.legame(g, nuova, 'genitore', adesso, 'motore', K))
        // i tratti di carattere (quelli per sempre) dei genitori passano con una probabilità del profilo
        if (this.relazioni) for (const g of [r.persona, coniuge.persona]) for (const t of this.relazioni.trattiDi(g, adesso)) {
          if (t.fino === null && d.numero() < this.regola('vive.tratti', 0.25) && !nuovi.some((x) => x.dati?.tratto === t.tratto)) nuovi.push(this.relazioni.fattoTratto(nuova, t.tratto, adesso, { per: K }))
        }
        this.giornale.scriviTanti(nuovi)
        this.politica.entra(nuova, c.codice, 'membro', adesso, 'motore', K)
        nati++
      }
      // morti di vecchiaia: dopo l'età del profilo, più probabili ogni cinque anni; il capo resta una proposta
      for (const r of vivi) {
        const e = eta(r.persona), da = this.regola('vive.vecchiaia', 60)
        if (e < da || occupati.has(r.persona)) continue
        if (d.numero() >= this.regola('vive.morte', 0.03) * (1 + (e - da) / 5)) continue
        if (r.persona === capo) {
          this.giornale.scrivi(this.fattoProposta('morte', c.codice, [r.persona], `vecchiaia, ${e} anni: muore il capo della casata`, adesso, K))
          occupati.add(r.persona); proposte++
        } else {
          this.giornale.scrivi({ genere: 'morte', chi: [r.persona], quando: adesso, origine: 'motore', da: this.firma, dati: { vecchiaia: true, per: K } })
          morti++
        }
      }
      // matrimoni combinati: un adulto libero con uno di un'altra casata, sesso diverso, età vicine (decide la card)
      for (const r of vivi) {
        if (!libero(r) || eta(r.persona) < 18 || eta(r.persona) > 40 || d.numero() >= this.regola('vive.matrimonio', 0.2)) continue
        const altri = [...this.rami.values()].filter((x) => x.casata && x.casata !== c.codice && x.sesso !== r.sesso && libero(x) && eta(x.persona) >= 18 && Math.abs(x.nato - r.nato) <= 15)
          .sort((a, b) => Math.abs(a.nato - r.nato) - Math.abs(b.nato - r.nato) || (a.persona < b.persona ? -1 : 1))
        const sposo = altri.find((x) => this.tutte.get(x.casata!)?.area === c.area) ?? altri[0]
        if (!sposo) continue
        this.giornale.scrivi(this.fattoProposta('matrimonio', c.codice, [r.persona, sposo.persona], `matrimonio combinato con la casata ${sposo.casata}`, adesso, K))
        occupati.add(r.persona); occupati.add(sposo.persona); proposte++
      }
    }
    return { stagione: n, nati, morti, proposte }
  }

  /** Le proposte aperte delle casate vive (morte del capo, matrimoni), per la card del master. */
  proposte(): PropostaCasata[] {
    this.pulisci()
    return [...this.aperte.values()].sort((a, b) => Number(a.codice.slice(3)) - Number(b.codice.slice(3))).map((f) => ({
      codice: f.codice, tipo: f.dati.tipo as 'morte' | 'matrimonio', casata: f.chi[0], persone: String(f.dati.persone).split('|'), perche: String(f.dati.perche ?? ''), quando: f.quando,
    }))
  }

  /** Il master conferma: la morte avviene (i governi fanno il resto) o il matrimonio si fa. Annullabile dall'esito. */
  conferma(proposta: string, quando: number): Fatto {
    this.pulisci()
    const f = this.aperte.get(proposta)
    if (!f) throw new Error(`Proposta inesistente o già decisa: ${proposta}`)
    const esito = this.giornale.scrivi({ genere: ESITO, chi: [f.chi[0]], quando, origine: 'master', da: this.firma, dati: { proposta, esito: 'confermata', per: proposta } })
    const persone = String(f.dati.persone).split('|')
    if (f.dati.tipo === 'morte') this.giornale.scrivi({ genere: 'morte', chi: [persone[0]], quando, origine: 'master', da: this.firma, dati: { vecchiaia: true, per: esito.codice } })
    else this.sposa(persone[0], persone[1], quando, 'master', esito.codice)
    return esito
  }

  /** Il master scarta la proposta: non succede niente. */
  scarta(proposta: string, quando: number): Fatto {
    this.pulisci()
    const f = this.aperte.get(proposta)
    if (!f) throw new Error(`Proposta inesistente o già decisa: ${proposta}`)
    return this.giornale.scrivi({ genere: ESITO, chi: [f.chi[0]], quando, origine: 'master', da: this.firma, dati: { proposta, esito: 'scartata', per: proposta } })
  }

  private fattoProposta(tipo: 'morte' | 'matrimonio', casata: string, persone: string[], perche: string, quando: number, per: string): FattoNuovo {
    return { genere: PROPOSTA, chi: [casata], a: persone, quando, segreto: true, origine: 'motore', da: this.firma, dati: { tipo, persone: persone.join('|'), perche, per } }
  }

  // ---------- leggere ----------

  casata(codice: string): Casata | null { this.pulisci(); return this.tutte.get(codice) ?? null }
  casate(area?: string): Casata[] {
    this.pulisci()
    return [...this.tutte.values()].filter((c) => !area || c.area === area).sort((a, b) => (a.codice < b.codice ? -1 : 1))
  }
  ramo(persona: string): Ramo | null {
    this.pulisci()
    const r = this.rami.get(persona)
    return r ? { ...r, genitori: [...r.genitori], figli: [...r.figli], coniugi: [...r.coniugi] } : null
  }
  /** L'albero di una casata: chi ne porta il sangue, vivo o storico, coi coniugi. */
  albero(casata: string): Ramo[] {
    this.pulisci()
    const dentro = [...this.rami.values()].filter((r) => r.casata === casata)
    const tutti = new Set(dentro.map((r) => r.persona))
    for (const r of dentro) for (const c of r.coniugi) tutti.add(c)
    return [...tutti].map((p) => this.ramo(p)!).filter(Boolean).sort((a, b) => a.nato - b.nato || (a.persona < b.persona ? -1 : 1))
  }

  /**
   * La linea di successione di una persona (Nico 17/12): prima i suoi discendenti in ordine di linea (il figlio
   * preferito e tutta la sua discendenza, poi il successivo), poi i fratelli con la loro, poi i rami cadetti più su. Solo
   * i vivi dell'anagrafe: gli avi storici si attraversano ma non ereditano.
   */
  linea(persona: string, massimo = 30): string[] {
    this.pulisci()
    const r = this.rami.get(persona)
    if (!r) return []
    const regola = (r.casata && this.tutte.get(r.casata)?.linea) || this.lineaBase()
    const ordina = (xs: string[]) => [...xs].sort((a, b) => {
      const ra = this.rami.get(a), rb = this.rami.get(b)
      const pa = regola === 'assoluta' || ra?.sesso === rb?.sesso ? 0 : (ra?.sesso === (regola === 'maschile' ? 'm' : 'f') ? -1 : 1)
      return pa || (ra?.nato ?? 0) - (rb?.nato ?? 0) || (a < b ? -1 : 1)
    })
    const out: string[] = [], visti = new Set([persona])
    const giu = (p: string, prof: number) => {
      if (prof > 12) return
      for (const c of ordina(this.rami.get(p)?.figli ?? [])) {
        if (visti.has(c)) continue
        visti.add(c)
        if (!this.rami.get(c)?.storico) out.push(c)
        giu(c, prof + 1)
      }
    }
    giu(persona, 0)
    let cur = r
    for (let su = 0; su < 8 && out.length < massimo; su++) {
      const gs = cur.genitori.map((g) => this.rami.get(g)).filter((x): x is Ramo => !!x)
      const g = gs.find((x) => x.casata && x.casata === r.casata) ?? gs.find((x) => x.sesso === (regola === 'femminile' ? 'f' : 'm')) ?? gs[0]
      if (!g) break
      visti.add(g.persona)
      giu(g.persona, 0)
      cur = g
    }
    return out.slice(0, massimo)
  }

  /** Chi prende il posto del capo morto di una casata: il primo vivo della sua linea (per Governi, opzione «erede»). */
  erede(fazione: string, defunto: string, vivo: (p: string) => boolean): string | null {
    if (!this.tutte.has(fazione)) return null
    return this.linea(defunto).find(vivo) ?? null
  }

  /** I titoli di una persona: quello della casata se ne è il capo, più quelli concessi. */
  titoliDi(persona: string): string[] {
    this.pulisci()
    const out = (this.titoli.get(persona) ?? []).map((f) => String(f.dati.titolo))
    for (const m of this.politica.fazioniDi(persona)) if (m.rango === 'capo' && this.tutte.has(m.fazione)) out.push(this.tutte.get(m.fazione)!.titolo)
    return [...new Set(out)]
  }

  /**
   * Il rango sociale (Nico 17/12 domanda 8): i titoli stanno sopra la scala dei mestieri, le cariche danno un rango
   * finché le tieni, vince il più alto. Chi è di una casata senza titolo è nobile (il primo gradino sopra i mestieri).
   */
  rangoSociale(persona: string, mestiere = 0): RangoSociale {
    const nobile = this.regola('rangoNobile', 6)
    const t = this.p.titoli
    const voci: RangoSociale[] = [{ rango: mestiere, perche: 'mestiere' }]
    if (this.politica.fazioniDi(persona).some((m) => this.tutte.has(m.fazione))) voci.push({ rango: nobile, perche: 'nobile di una casata' })
    for (const x of this.titoliDi(persona)) {
      const i = t.indexOf(x)
      voci.push({ rango: nobile + (i >= 0 ? t.length - i : 1), perche: `titolo: ${x}` })
    }
    const c = this.rangoCariche(persona)
    if (c > 0) voci.push({ rango: c, perche: 'carica' })
    return voci.reduce((a, b) => (b.rango > a.rango ? b : a))
  }

  // ---------- giornale ----------

  private fattoGenealogia(persona: string, casata: string | null, quando: number, origine: Origine, per: string | undefined, d: DatiAvo): FattoNuovo {
    const dati: Record<string, string | number | boolean> = { anno: d.anno, sesso: d.sesso, storico: d.storico }
    for (const k of ['nome', 'morto', 'titolo', 'impresa', 'macchia'] as const) if (d[k] != null) dati[k] = d[k] as string | number
    if (per) dati.per = per
    return { genere: GENEALOGIA, chi: [persona], a: casata ? [casata] : [], quando, origine, da: this.firma, dati }
  }
  private legame(a: string, b: string, ruolo: 'genitore' | 'coniuge', quando: number, origine: Origine, per?: string): FattoNuovo {
    const dati: Record<string, string> = { tipo: FAMIGLIA, ruolo }
    if (per) dati.per = per
    return { genere: LEGAME, chi: [a], a: [b], quando, origine, da: this.firma, dati }
  }

  private nuovoRamo(p: string): Ramo {
    let r = this.rami.get(p)
    if (!r) {
      r = { persona: p, nome: null, sesso: 'm', nato: 0, morto: null, storico: false, casata: null, genitori: [], figli: [], coniugi: [], titolo: null, impresa: null, macchia: null }
      this.rami.set(p, r)
    }
    return r
  }
  private aggiungi(v: string[], x: string): void { if (!v.includes(x)) v.push(x) }

  private nasce(causa: string, figlio_: string): void { (this.nati.get(causa) ?? this.nati.set(causa, []).get(causa)!).push(figlio_) }

  private tieni(f: Fatto): void {
    if (f.annullato) return
    if (typeof f.dati.per === 'string') this.nasce(f.dati.per, f.codice)
    if (f.genere === CASATA) {
      const c = f.chi[0]
      this.tutte.set(c, {
        codice: c, nome: c, area: f.dove ?? '', rilievo: f.dati.rilievo as Rilievo, titolo: String(f.dati.titolo), feudo: typeof f.dati.feudo === 'string' ? f.dati.feudo : null,
        motto: String(f.dati.motto ?? ''), colori: String(f.dati.colori ?? ''), linea: f.dati.linea as RegolaLinea, origine: f.dati.origine as OrigineCasata, fatto: f.codice, dal: f.quando,
      })
    } else if (f.genere === FAZIONE) {
      const c = this.tutte.get(f.chi[0])
      if (c) c.nome = String(f.dati.nome)
    } else if (f.genere === GENEALOGIA) {
      const r = this.nuovoRamo(f.chi[0])
      r.sesso = f.dati.sesso === 'f' ? 'f' : 'm'
      r.nato = num(f.dati.anno, 0)
      r.storico = f.dati.storico === true
      r.morto = typeof f.dati.morto === 'number' ? f.dati.morto : null
      r.casata = f.a[0] ?? r.casata
      for (const k of ['nome', 'titolo', 'impresa', 'macchia'] as const) r[k] = typeof f.dati[k] === 'string' ? (f.dati[k] as string) : r[k]
    } else if (f.genere === LEGAME && f.dati.tipo === FAMIGLIA) {
      const a = this.nuovoRamo(f.chi[0]), b = this.nuovoRamo(f.a[0])
      if (f.dati.ruolo === 'genitore') { this.aggiungi(a.figli, b.persona); this.aggiungi(b.genitori, a.persona) } else { this.aggiungi(a.coniugi, b.persona); this.aggiungi(b.coniugi, a.persona) }
    } else if (f.genere === TITOLO) (this.titoli.get(f.chi[0]) ?? this.titoli.set(f.chi[0], []).get(f.chi[0])!).push(f)
    else if (f.genere === MATRIMONIO) this.matrimoni.set(f.codice, f)
    else if (f.genere === STAGIONE) this.ultimaStagione = Math.max(this.ultimaStagione, num(f.dati.stagione, -1))
    else if (f.genere === PROPOSTA) this.aperte.set(f.codice, f)
    else if (f.genere === ESITO) this.aperte.delete(String(f.dati.proposta))
  }

  /** Rilegge tutto dal giornale (all'avvio e dopo un Annulla che tocca l'albero: rari). */
  private rileggi(): void {
    this.tutte.clear(); this.rami.clear(); this.titoli.clear(); this.matrimoni.clear(); this.nati.clear(); this.aperte.clear()
    this.ultimaStagione = -1
    const fatti = this.giornale.leggi({ generi: [...PROPRI, FAZIONE, LEGAME], limite: 1_000_000 }).reverse()
    for (const f of fatti) if (f.genere !== FAZIONE && f.genere !== LEGAME) this.tieni(f)
    for (const f of fatti) if (f.genere === FAZIONE || (f.genere === LEGAME && (f.dati.tipo === FAMIGLIA || f.dati.tipo === ALLEANZA || typeof f.dati.per === 'string'))) this.tieni(f)
    // una stagione annullata non si rifà (darebbe gli stessi eventi): conta anche lei
    for (const f of this.giornale.leggi({ generi: [STAGIONE], annullati: true, limite: 1 })) this.ultimaStagione = Math.max(this.ultimaStagione, num(f.dati.stagione, -1))
    // i fatti che scrivo per gli altri motori (morti, tratti) si annullano con la loro causa
    for (const f of this.giornale.leggi({ generi: ['morte', 'tratto'], limite: 1_000_000 }).reverse()) if (typeof f.dati.per === 'string' && f.da === this.firma) this.nasce(f.dati.per, f.codice)
    this.sporco = false
  }
  private pulisci(): void { if (this.sporco) this.rileggi() }

  private alFatto(f: Fatto, cosa: 'scritto' | 'annullato'): void {
    const mio = PROPRI.includes(f.genere) || (f.genere === LEGAME && (f.dati.tipo === FAMIGLIA || f.dati.tipo === ALLEANZA))
    if (cosa === 'annullato') {
      if (mio || this.tutte.has(f.chi[0])) this.sporco = true
      // annullata una causa (la casata, un matrimonio), si annulla tutto ciò che ha fatto nascere, dall'ultimo
      const figli = this.nati.get(f.codice) ?? []
      this.nati.delete(f.codice)
      for (const c of [...figli].reverse()) if (!this.giornale.fatto(c)?.annullato) this.giornale.annulla(c, `annullato ${f.codice}`)
      return
    }
    if (this.sporco) return // si rilegge tutto alla prossima lettura
    if (mio || f.genere === FAZIONE || (f.genere === LEGAME && typeof f.dati.per === 'string')) this.tieni(f)
    else if (typeof f.dati.per === 'string' && f.da === this.firma) this.nasce(f.dati.per, f.codice)
  }
}

interface DatiAvo { anno: number; sesso: Sesso; nome: string | null; storico: boolean; morto?: number; titolo?: string; impresa?: string; macchia?: string }
