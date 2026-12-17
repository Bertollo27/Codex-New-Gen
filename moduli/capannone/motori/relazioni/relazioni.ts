// IL MOTORE DELLE RELAZIONI (capannone, filone sociale del piano approvato da Nico il 17/12/2026). Calcola la STIMA di
// una persona verso un'altra e tiene i suoi TRATTI, leggendo e scrivendo solo sul giornale dei fatti. Niente tabelle
// sue: legami, tratti e ritocchi del master sono fatti anche loro, così l'Annulla del giornale vale per tutto.
// Regole decise da Nico in SCHEDA.md; i numeri da tarare sono regole della matrioska del nucleo (motore «relazioni»).

import { registraMotore } from '../../../../server/porta.ts'
import type { Fatto, FattoNuovo, Origine } from '../../forme/fatti.ts'
import type { Catalogo, EffettiTratto, GenereFatto, Legame, MotivoStima, Stima, Tratto, TrattoAddosso, ValoriRelazioni } from '../../forme/relazioni.ts'
import type { Giornale } from '../giornale/giornale.ts'
import CATALOGO_BASE from './catalogo.json' with { type: 'json' }

// ---------- gradini, regole, profili ----------

/** Scala −100..+100 in 9 gradini da 20 punti, Neutrale largo il doppio (Nico 11/12/2026). */
export const GRADINI = [
  { da: -100, nome: 'Nemico giurato' }, { da: -79, nome: 'Ostile' }, { da: -59, nome: 'Diffidente' }, { da: -39, nome: 'Freddo' },
  { da: -19, nome: 'Neutrale' }, { da: 20, nome: 'Cordiale' }, { da: 40, nome: 'Amichevole' }, { da: 60, nome: 'Fidato' }, { da: 80, nome: 'Devoto' },
] as const
export const gradinoDi = (punti: number): string => [...GRADINI].reverse().find((g) => punti >= g.da)!.nome

/** L'albero delle regole nella matrioska del nucleo. */
export const ALBERO_RELAZIONI = {
  _nome: 'Relazioni',
  acceso: true,
  pesi: { _nome: 'Peso dei fatti fuori catalogo', lieve: 5, serio: 15, enorme: 40 },
  memoria: { _nome: 'Memoria', giorni: 30 },
  // quota della stima che passa per tipo di legame (Nico 13/12/2026); un tipo nuovo vale 0
  legami: { _nome: 'Legami', famiglia: 0.5, alleanza: 0.25, fazione: 0.25, lavoro: 0 },
  ripetizione: { _nome: 'Ripetizione', fattore: 0.5 },
  tratti: { _nome: 'Tratti', testimoneIdeale: 0.25, affinita: 10, cambiano: true },
}
export const PROFILI_RELAZIONI = [
  { codice: 'relazioni-spento', nome: 'Spento', blocco: '', descrizione: 'Nessuna stima calcolata.', valori: { acceso: false } },
  { codice: 'relazioni-normale', nome: 'Normale', blocco: '', descrizione: 'I numeri decisi: memoria di un mese, legami a metà, ripetizioni a metà.', valori: {} },
  { codice: 'relazioni-permalosi', nome: 'Permalosi', blocco: '', descrizione: 'Si ricorda a lungo e i legami pesano di più.',
    valori: { 'memoria.giorni': 90, 'legami.famiglia': 0.75, 'legami.alleanza': 0.5, 'legami.fazione': 0.5 } },
  { codice: 'relazioni-indulgenti', nome: 'Indulgenti', blocco: '', descrizione: 'Si dimentica in fretta e i legami contano poco.',
    valori: { 'memoria.giorni': 10, 'legami.famiglia': 0.25, 'legami.alleanza': 0.1, 'legami.fazione': 0.1 } },
]

let iscritto = false
/** Iscrive il motore al nucleo dalla porta (una volta per processo): regole e profili diventano la sua matrioska. */
export function iscriviRelazioni(): void {
  if (iscritto) return
  registraMotore({ id: 'relazioni', nome: 'Relazioni (stima e tratti)', famiglia: 'simulazione', albero: ALBERO_RELAZIONI, profili: PROFILI_RELAZIONI })
  iscritto = true
}

/** I valori di base dell'albero, spianati («blocco.voce»). */
export function valoriBase(o: Record<string, unknown> = ALBERO_RELAZIONI, pre = ''): ValoriRelazioni {
  const out: ValoriRelazioni = {}
  for (const [k, v] of Object.entries(o)) {
    if (k.startsWith('_')) continue
    const p = pre ? `${pre}.${k}` : k
    if (v && typeof v === 'object' && !Array.isArray(v)) Object.assign(out, valoriBase(v as Record<string, unknown>, p))
    else out[p] = v
  }
  return out
}

// ---------- generi propri del motore ----------
export const LEGAME = 'legame'
export const TRATTO = 'tratto'
export const RITOCCO = 'ritocco-stima'
const RITOCCO_GENERE: GenereFatto = { id: RITOCCO, nome: 'Ritocco del master', punti: 0, gravita: 'lieve', sbiadisce: false, chiStima: 'chi' }
const PROPRI = new Set([LEGAME, TRATTO])
const GIORNO = 1440
const MAX_LETTI = 30_000

const num = (v: unknown, d: number) => (typeof v === 'number' && Number.isFinite(v) ? v : d)
const codiceN = (c: string) => Number(c.slice(3))
const tondo = (x: number) => Math.sign(x) * Math.round(Math.abs(x))

export interface OpzioniRelazioni {
  catalogo?: Catalogo
  /** Le regole valide per una persona (matrioska del nucleo con i ritocchi della sua scheda); di base i valori di base. */
  regole?: (persona: string) => ValoriRelazioni
  /** Il nome con cui il motore firma i fatti che scrive. */
  da?: string
  /**
   * Di base i fatti nati dopo l'apertura si tengono in memoria (letture che non crescono con la storia). false = ogni
   * lettura della coppia passa da giornale.conosciuti(da, limite, verso): per chi ci mette davanti una sua vista del
   * giornale (la politica, con la fazione che sa ciò che sanno i membri).
   */
  memoria?: boolean
}

export class Relazioni {
  readonly generi: Map<string, GenereFatto>
  readonly tratti: Map<string, Tratto>
  private regole: (persona: string) => ValoriRelazioni
  private firma: string
  private legamiDi = new Map<string, Legame[]>()
  private addosso = new Map<string, TrattoAddosso[]>()
  private nati = new Map<string, string[]>() // fatto che ha cambiato qualcuno → i fatti «tratto» che ha fatto nascere
  private smetti: () => void
  private smettiImparati: () => void
  readonly giornale: Giornale
  /**
   * I fatti che contano per le stime nati dopo l'apertura, tenuti in memoria dall'ascoltatore: per ogni persona coinvolta
   * la sua lista, e chi li ha saputi dopo. Quelli di prima si leggono dal giornale entro il «confine» (letture limitate):
   * così il costo di una lettura non cresce con la storia scritta mentre il motore lavora.
   */
  private confine: { id: number; quando: number }
  private memoria: boolean
  /** da → verso → i fatti nuovi in cui verso ha fatto o subito e che da sa (c'era, o l'ha saputo dopo) */
  private coppie = new Map<string, Map<string, Fatto[]>>()
  /** numero del fatto (FT-n → n: chiavi numeriche, più leggere) → fatto */
  private inMemoria = new Map<number, Fatto>()
  /** fatto → chi l'ha saputo dopo (per toglierlo dalle coppie) */
  private saputiDi = new Map<string, Set<string>>()

  constructor(giornale: Giornale, o: OpzioniRelazioni = {}) {
    this.giornale = giornale
    const c = o.catalogo ?? (CATALOGO_BASE as Catalogo)
    this.generi = new Map([[RITOCCO, RITOCCO_GENERE], ...c.generi.map((g) => [g.id, g] as const)])
    this.tratti = new Map(c.tratti.map((t) => [t.id, t]))
    for (const g of c.generi) if (g.diventa && !this.tratti.has(g.diventa.tratto)) throw new Error(`Il genere ${g.id} dà un tratto sconosciuto: ${g.diventa.tratto}`)
    const base = valoriBase()
    this.regole = o.regole ?? (() => base)
    this.firma = o.da ?? 'relazioni'
    // legami e tratti si rileggono dal giornale (dal più vecchio), poi si tengono aggiornati ascoltando
    for (const f of giornale.leggi({ generi: [LEGAME, TRATTO], limite: 100_000 }).reverse()) this.tieni(f)
    this.memoria = o.memoria !== false
    this.confine = this.memoria ? giornale.confine() : { id: 0, quando: 0 }
    this.smetti = giornale.ascolta(this.firma, '*', (f, cosa) => this.alFatto(f, cosa))
    this.smettiImparati = giornale.ascoltaImparati(this.firma, (p, codice) => this.saputo(p, codice))
  }

  /** Smette di ascoltare il giornale (il giornale resta aperto: è di tutti). */
  chiudi(): void { this.smetti(); this.smettiImparati() }

  /** Se il fatto può dare punti di stima (stessa prova di calcola()). */
  private conta(f: Fatto): boolean {
    if (PROPRI.has(f.genere)) return false
    return this.generi.has(f.genere) || typeof f.dati.punti === 'number' || typeof f.dati.segno === 'number'
  }

  /** Chi c'era e lo sa: chi l'ha fatto, i testimoni, chi l'ha subito se non è segreto. */
  private presenti(f: Fatto): string[] {
    const v = f.segreto ? [...f.chi, ...f.testimoni] : [...f.chi, ...f.testimoni, ...f.a]
    return v.length > 1 ? [...new Set(v)] : v
  }
  // le stime vanno sempre verso chi ha fatto o chi ha subito (mai verso un testimone): bastano quelle coppie
  private coinvolti(f: Fatto): string[] { return f.a.length ? [...new Set([...f.chi, ...f.a])] : f.chi }
  private metti(da: string, f: Fatto, verso: string[]): void {
    let mie = this.coppie.get(da)
    if (!mie) this.coppie.set(da, mie = new Map())
    for (const v of verso) if (v !== da) { const l = mie.get(v); if (l) l.push(f); else mie.set(v, [f]) }
  }

  private ricorda(f: Fatto): void {
    if (!this.memoria || !this.conta(f) || this.inMemoria.has(codiceN(f.codice))) return
    this.inMemoria.set(codiceN(f.codice), f)
    const verso = this.coinvolti(f)
    for (const da of this.presenti(f)) this.metti(da, f, verso)
  }

  private saputo(p: string, codice: string): void {
    const f = this.inMemoria.get(codiceN(codice))
    if (!f || this.presenti(f).includes(p)) return
    const chi = this.saputiDi.get(codice) ?? this.saputiDi.set(codice, new Set()).get(codice)!
    if (chi.has(p)) return
    chi.add(p)
    this.metti(p, f, this.coinvolti(f))
  }

  private dimentica(codici: Iterable<string>): void {
    const via = new Set<string>()
    for (const c of codici) if (this.inMemoria.has(codiceN(c))) via.add(c)
    if (!via.size) return
    const toccate: [string, string][] = []
    for (const c of via) {
      const f = this.inMemoria.get(codiceN(c))!
      for (const da of new Set([...this.presenti(f), ...(this.saputiDi.get(c) ?? [])])) for (const verso of this.coinvolti(f)) toccate.push([da, verso])
      this.inMemoria.delete(codiceN(c))
      this.saputiDi.delete(c)
    }
    for (const [da, verso] of toccate) {
      const mie = this.coppie.get(da), l = mie?.get(verso)
      if (!mie || !l) continue
      const resto = l.filter((f) => !via.has(f.codice))
      if (resto.length) mie.set(verso, resto); else mie.delete(verso)
    }
  }

  /** I fatti in cui c'entra «verso» e che «da» sa: quelli di prima dal giornale, quelli nuovi dalla memoria. */
  private fattiDellaCoppia(da: string, verso: string): Fatto[] {
    if (!this.memoria) return this.giornale.conosciuti(da, MAX_LETTI, verso)
    const vecchi = this.giornale.conosciutiFino(da, verso, this.confine, MAX_LETTI)
    const nuovi = this.coppie.get(da)?.get(verso)
    return nuovi?.length ? [...vecchi, ...nuovi] : vecchi
  }

  // ---------- scrivere: legami, tratti, ritocchi ----------

  /** Fatti «legame» pronti da scrivere (in una transazione sola con giornale.scriviTanti). */
  fattoLegame(a: string, b: string, tipo: string, quando: number, origine: Origine = 'motore', punti?: number): FattoNuovo {
    if (!/^[a-z][a-z0-9-]{0,29}$/.test(tipo)) throw new Error(`Tipo di legame non valido: ${tipo}`)
    if (a === b) throw new Error('Un legame vuole due persone diverse')
    return { genere: LEGAME, chi: [a], a: [b], quando, origine, da: this.firma, dati: punti == null ? { tipo } : { tipo, punti: Math.round(punti) } }
  }
  lega(a: string, b: string, tipo: string, quando: number, origine: Origine = 'motore', punti?: number): Fatto {
    return this.giornale.scrivi(this.fattoLegame(a, b, tipo, quando, origine, punti))
  }

  /** Un tratto addosso a una persona, per sempre o per qualche giorno. */
  fattoTratto(persona: string, tratto: string, quando: number, o: { giorni?: number; origine?: Origine; per?: string } = {}): FattoNuovo {
    if (!this.tratti.has(tratto)) throw new Error(`Tratto sconosciuto: ${tratto}`)
    const dati: Record<string, string | number> = { tratto }
    if (o.giorni) dati.fino = quando + Math.round(o.giorni * GIORNO)
    if (o.per) dati.per = o.per
    return { genere: TRATTO, chi: [persona], quando, segreto: true, origine: o.origine ?? 'motore', da: this.firma, dati }
  }
  daiTratto(persona: string, tratto: string, quando: number, o: { giorni?: number; origine?: Origine; per?: string } = {}): Fatto {
    return this.giornale.scrivi(this.fattoTratto(persona, tratto, quando, o))
  }

  /**
   * Il ritocco del master (Nico 11/12): un fatto che si somma, lo sa solo chi stima, i flussi continuano sopra.
   * Veloce = per una cosa straordinaria al tavolo, si toglie a fine scena con chiudiVeloci; permanente = resta.
   */
  ritocca(da: string, verso: string, punti: number, quando: number, o: { veloce?: boolean; motivo?: string } = {}): Fatto {
    const n = Math.round(Number(punti))
    if (!Number.isFinite(n) || !n) throw new Error('Il ritocco dice di quanti punti cambia la stima (es. +15 o −20)')
    const dati: Record<string, string | number | boolean> = { punti: Math.max(-200, Math.min(200, n)) }
    if (o.veloce) dati.veloce = true
    if (o.motivo?.trim()) dati.motivo = o.motivo.trim().slice(0, 200)
    return this.giornale.scrivi({ genere: RITOCCO, chi: [da], a: [verso], quando, segreto: true, origine: 'master', da: this.firma, dati })
  }

  /** Fine scena o sessione: i ritocchi veloci si annullano e la stima torna quella calcolata. Torna quanti. */
  chiudiVeloci(motivo = 'fine della scena'): number {
    const veloci = this.giornale.leggi({ generi: [RITOCCO], limite: 100_000 }).filter((f) => f.dati.veloce === true)
    for (const f of veloci) this.giornale.annulla(f.codice, motivo)
    return veloci.length
  }

  // ---------- riassumere i fatti sbiaditi ----------

  /**
   * I fatti lievi già sbiaditi per tutti quelli che li sanno escono dal giornale e resta il conto per persona (Nico
   * 17/12/2026, «Riassumerli»). Un fatto resta finché anche uno solo lo ricorda: memoria più lunga nella sua scheda, o un
   * tratto che non dimentica (rancoroso). Alle stime non cambia niente: un fatto sbiadito vale già zero. Torna quanti.
   */
  riassumiSbiaditi(adesso: number, limite = 5000): number {
    const sbiadenti = [...this.generi.values()].filter((g) => g.sbiadisce).map((g) => g.id)
    const base = this.regole('')
    const prima = adesso - Math.max(0, num(base['memoria.giorni'], 30)) * GIORNO
    // si guarda solo il tratto nuovo dall'ultima volta; ogni 30 volte tutto, per i fatti trattenuti da memorie lunghe
    const dal = ++this.giriRiassunto % 30 === 0 ? 0 : this.riassuntoFino
    const ricorda = new Map<string, { giorni: number; negativiMai: boolean; positiviMai: boolean; ideali: Set<string> }>()
    const memoriaDi = (p: string) => {
      let m = ricorda.get(p)
      if (!m) {
        const miei = this.trattiDi(p, adesso).map((t) => this.tratti.get(t.tratto)).filter((t): t is Tratto => !!t)
        const ef = unisci(miei.map((t) => t.effetti ?? {}))
        m = { giorni: ef.giorni ?? Math.max(0, num(this.regole(p)['memoria.giorni'], 30)), negativiMai: ef.negativiMai, positiviMai: ef.positiviMai, ideali: new Set(miei.filter((t) => t.famiglia === 'ideale').map((t) => t.id)) }
        ricorda.set(p, m)
      }
      return m
    }
    // chi lo ricorda ancora: memoria più lunga, oppure un tratto che non dimentica quel segno (per chi giudica da un
    // ideale il segno è quello dell'ideale)
    const loRicorda = (p: string, f: Fatto) => {
      const m = memoriaDi(p)
      if (f.quando + m.giorni * GIORNO > adesso) return true
      if (!m.negativiMai && !m.positiviMai) return false
      const g = this.generi.get(f.genere)
      const base = typeof f.dati.punti === 'number' ? f.dati.punti : g?.punti ?? 0
      const ideale = g?.ideali ? [...m.ideali].find((i) => g.ideali![i]) : undefined
      const segno = ideale && !f.a.includes(p) && !f.chi.includes(p) ? g!.ideali![ideale] : Math.sign(base)
      return (segno < 0 && m.negativiMai) || (segno > 0 && m.positiviMai)
    }
    const candidati = this.giornale.vecchi(sbiadenti, prima, limite, dal)
    this.riassuntoFino = candidati.length === limite ? candidati.at(-1)!.quando : prima
    const via = candidati.filter((f) => f.genere !== RITOCCO && !this.giornale.chiSa(f).some((p) => loRicorda(p, f))).map((f) => f.codice)
    if (!via.length) return 0
    const tolti = this.giornale.riassumiFatti(via)
    this.dimentica(via)
    return Object.values(tolti).reduce((n, t) => n + t.fatti, 0)
  }
  private riassuntoFino = 0
  private giriRiassunto = 0

  // ---------- leggere ----------

  legami(persona: string): Legame[] { return [...(this.legamiDi.get(persona) ?? [])] }

  /** I tratti addosso a una persona in quel momento. */
  trattiDi(persona: string, adesso: number): TrattoAddosso[] {
    return (this.addosso.get(persona) ?? []).filter((t) => t.dal <= adesso && (t.fino == null || t.fino > adesso))
  }

  /** La stima di una persona verso un'altra, coi suoi motivi. */
  stimaVerso(da: string, verso: string, adesso: number): Stima {
    if (da === verso) return { punti: 0, gradino: gradinoDi(0), motivi: [] }
    // la stessa domanda nello stesso momento, senza cambi sul giornale né nelle regole, ha la stessa risposta
    const regole = this.regole(da)
    if (this.memo.versione !== this.giornale.versione || this.memo.adesso !== adesso) this.memo = { versione: this.giornale.versione, adesso, stime: new Map() }
    const chiave = `${da}>${verso}`
    const gia = this.memo.stime.get(chiave)
    if (gia && gia.regole === regole) return gia.stima
    const stima = this.stimaNuova(da, verso, adesso)
    if (this.memo.stime.size < 1000) this.memo.stime.set(chiave, { regole, stima })
    return stima
  }

  private memo: { versione: number; adesso: number; stime: Map<string, { regole: ValoriRelazioni; stima: Stima }> } = { versione: -1, adesso: -1, stime: new Map() }

  private stimaNuova(da: string, verso: string, adesso: number): Stima {
    // ogni motivo verso qualcuno nasce da un fatto in cui c'entra lui: bastano quelli (pochi), non tutti quelli che so
    const tutte = this.calcola(da, adesso, this.fattiDellaCoppia(da, verso), verso)
    if (tutte === null) return { punti: 0, gradino: gradinoDi(0), motivi: [], spento: true }
    return tutte.get(verso) ?? { punti: 0, gradino: gradinoDi(0), motivi: [] }
  }

  /** Il gradino come condizione di nodi, eventi e tag («almeno Cordiale»): per gradino, mai per numero. */
  almeno(da: string, verso: string, gradino: string, adesso: number): boolean {
    const g = GRADINI.find((x) => x.nome.toLowerCase() === gradino.trim().toLowerCase())
    if (!g) throw new Error(`Gradino sconosciuto: ${gradino}`)
    return this.stimaVerso(da, verso, adesso).punti >= g.da
  }

  /** Quello che vedono i giocatori (Nico 13/12): solo la parola del gradino, mai i punti né i motivi. */
  perGiocatori(da: string, verso: string, adesso: number): { gradino: string } {
    return { gradino: this.stimaVerso(da, verso, adesso).gradino }
  }

  /**
   * Tutte le stime di una persona verso chi conosce, calcolate dai fatti che lei conosce (Nico 11/12: contano solo i
   * fatti visti, scoperti o noti). null se il motore è spento per lei.
   */
  stimeDi(da: string, adesso: number): Map<string, Stima> | null {
    return this.calcola(da, adesso, this.giornale.conosciuti(da, MAX_LETTI))
  }

  /** Il calcolo vero, sui fatti dati; con «solo» tiene una persona sola. */
  private calcola(da: string, adesso: number, letti: Fatto[], solo?: string): Map<string, Stima> | null {
    const v = this.regole(da)
    if (v.acceso === false) return null
    const giorniBase = Math.max(0, num(v['memoria.giorni'], 30))
    const fattore = Math.max(0, Math.min(1, num(v['ripetizione.fattore'], 0.5)))
    const quotaIdeale = Math.max(0, Math.min(1, num(v['tratti.testimoneIdeale'], 0.25)))
    const quotaDi = (tipo: string) => Math.max(0, Math.min(1, num(v[`legami.${tipo}`], 0)))
    const peso = (g: string | null) => num(g ? v[`pesi.${g}`] : 0, 0)

    const miei = this.trattiDi(da, adesso).map((t) => this.tratti.get(t.tratto)!).filter(Boolean)
    const ef = unisci(miei.map((t) => t.effetti ?? {}))
    const ideali = miei.filter((t) => t.famiglia === 'ideale')
    const legati = new Map<string, { quota: number; tipo: string }>()
    for (const l of this.legami(da)) { const q = quotaDi(l.tipo); if (!legati.has(l.con) || q > legati.get(l.con)!.quota) legati.set(l.con, { quota: q, tipo: l.tipo }) }

    const motivi = new Map<string, MotivoStima[]>()
    const metti = (verso: string, m: MotivoStima) => { if (verso !== da && (!solo || verso === solo)) (motivi.get(verso) ?? motivi.set(verso, []).get(verso)!).push(m) }
    const volte = new Map<string, number>()

    // dal più vecchio, così la ripetizione conta in ordine (stesso ordine qualunque sia la lettura)
    const fatti = [...letti].sort((x, y) => x.quando - y.quando || codiceN(x.codice) - codiceN(y.codice))
    for (const f of fatti) {
      if (PROPRI.has(f.genere) || f.quando > adesso) continue
      const g = this.generi.get(f.genere)
      const segno = typeof f.dati.segno === 'number' ? Math.sign(f.dati.segno) : 0
      const base = typeof f.dati.punti === 'number' ? f.dati.punti : g ? g.punti : segno * peso(f.gravita)
      if (!base) continue
      const alContrario = g?.chiStima === 'chi'
      const stimatori = alContrario ? f.chi : f.a, bersagli = alContrario ? f.a : f.chi
      // tipo = per chi pesa il fatto: la ripetizione conta lo stesso fatto alla stessa persona, non fatti a persone diverse
      const parti: { quanto: number; perche: string; tipo: string }[] = []
      if (stimatori.includes(da)) parti.push({ quanto: base, perche: f.genere === RITOCCO ? 'ritocco del master' : alContrario ? 'gli è successo' : 'l\'ha subito', tipo: da })
      else {
        const l = stimatori.filter((s) => (legati.get(s)?.quota ?? 0) > 0).sort((x, y) => legati.get(y)!.quota - legati.get(x)!.quota)[0]
        if (l) parti.push({ quanto: base * legati.get(l)!.quota, perche: `è toccato a ${l} (${legati.get(l)!.tipo})`, tipo: l })
        const ideale = !alContrario && g?.ideali ? ideali.find((t) => g.ideali![t.id]) : undefined
        if (ideale) parti.push({ quanto: Math.abs(base) * g!.ideali![ideale.id] * quotaIdeale, perche: `crede in ${ideale.nome}`, tipo: `ideale:${[...stimatori].sort().join(',')}` })
      }
      if (!parti.length) continue
      const sbiadisce = g ? g.sbiadisce : f.gravita === 'lieve'
      for (const p of parti) {
        let x = p.quanto
        if (f.genere !== RITOCCO) {
          if (x > 0) x *= ef.positivi
          if (x < 0) x *= ef.negativi
          x *= ef.tutti
          for (const t of g?.temi ?? []) x *= ef.temi[t] ?? 1
        }
        const mai = (x < 0 && ef.negativiMai) || (x > 0 && ef.positiviMai)
        const giorni = ef.giorni ?? giorniBase
        const memoria = !sbiadisce || mai ? 1 : giorni ? Math.max(0, 1 - (adesso - f.quando) / (giorni * GIORNO)) : 0
        if (!memoria) continue
        for (const b of bersagli) {
          let rip = 1
          if (f.genere !== RITOCCO) {
            const k = `${b}|${f.genere}|${p.tipo}`
            const n = volte.get(k) ?? 0
            volte.set(k, n + 1)
            rip = fattore ** n
          }
          const punti = tondo(x * memoria * rip)
          if (punti) metti(b, { fatto: f.codice, genere: f.genere, nome: g?.nome ?? f.genere, punti, pieni: base, perche: p.perche, quando: f.quando })
        }
      }
    }

    // stime di partenza scritte sui legami (il master le scrive in Officina)
    for (const l of this.legami(da)) {
      const p = this.puntiLegame.get(l.fatto)
      if (p) metti(l.con, { fatto: l.fatto, genere: LEGAME, nome: `Stima di partenza (${l.tipo})`, punti: p, pieni: p, perche: 'scritta sul legame', quando: 0 })
    }

    // affinità di partenza e tratti verso tutti: solo fra chi si conosce già (Nico 13/12: fra PNG solo legami e fatti)
    const affinita = num(v['tratti.affinita'], 10)
    const conosciuti = new Set([...motivi.keys(), ...legati.keys()])
    conosciuti.delete(da)
    if (solo) for (const p of conosciuti) if (p !== solo) conosciuti.delete(p)
    const stime = new Map<string, Stima>()
    for (const verso of conosciuti) {
      const loro = this.trattiDi(verso, adesso).map((t) => this.tratti.get(t.tratto)!).filter(Boolean)
      const aff = affinita * somiglianza(miei, loro)
      if (aff) metti(verso, { fatto: 'affinita', genere: 'affinita', nome: 'Affinità di carattere', punti: aff, pieni: aff, perche: aff > 0 ? 'si somigliano' : 'sono opposti', quando: 0 })
      for (const t of miei) if (t.effetti?.versoTutti) metti(verso, { fatto: `tratto:${t.id}`, genere: TRATTO, nome: t.nome, punti: t.effetti.versoTutti, pieni: t.effetti.versoTutti, perche: 'è il suo carattere adesso', quando: 0 })
      const m = motivi.get(verso)
      if (!m?.length) continue
      const punti = Math.max(-100, Math.min(100, m.reduce((s, x) => s + x.punti, 0)))
      stime.set(verso, { punti, gradino: gradinoDi(punti), motivi: m })
    }
    return stime
  }

  // ---------- ascoltare il giornale ----------
  private puntiLegame = new Map<string, number>()

  private tieni(f: Fatto): void {
    if (f.genere === LEGAME) {
      const tipo = String(f.dati.tipo ?? '')
      for (const [x, y] of [[f.chi[0], f.a[0]], [f.a[0], f.chi[0]]] as const) {
        if (!x || !y) continue
        const l = this.legamiDi.get(x) ?? this.legamiDi.set(x, []).get(x)!
        l.push({ con: y, tipo, fatto: f.codice })
      }
      if (typeof f.dati.punti === 'number') this.puntiLegame.set(f.codice, f.dati.punti)
    } else if (f.genere === TRATTO) {
      const t: TrattoAddosso = { tratto: String(f.dati.tratto), fatto: f.codice, dal: f.quando, fino: typeof f.dati.fino === 'number' ? f.dati.fino : null }
      for (const p of f.chi) (this.addosso.get(p) ?? this.addosso.set(p, []).get(p)!).push(t)
      if (typeof f.dati.per === 'string') (this.nati.get(f.dati.per) ?? this.nati.set(f.dati.per, []).get(f.dati.per)!).push(f.codice)
    }
  }

  private togli(f: Fatto): void {
    if (f.genere === LEGAME) {
      for (const p of [...f.chi, ...f.a]) this.legamiDi.set(p, (this.legamiDi.get(p) ?? []).filter((l) => l.fatto !== f.codice))
      this.puntiLegame.delete(f.codice)
    } else if (f.genere === TRATTO) {
      for (const p of f.chi) this.addosso.set(p, (this.addosso.get(p) ?? []).filter((t) => t.fatto !== f.codice))
    }
  }

  private alFatto(f: Fatto, cosa: 'scritto' | 'annullato'): void {
    if (PROPRI.has(f.genere)) { if (cosa === 'scritto') this.tieni(f); else this.togli(f); return }
    if (cosa === 'scritto') this.ricorda(f)
    else this.dimentica([f.codice])
    // annullato un fatto che aveva cambiato qualcuno: si tolgono anche i tratti che aveva fatto nascere
    if (cosa === 'annullato') {
      for (const c of this.nati.get(f.codice) ?? []) if (!this.giornale.fatto(c)?.annullato) this.giornale.annulla(c, `annullato ${f.codice}`)
      this.nati.delete(f.codice)
      return
    }
    const g = this.generi.get(f.genere)
    if (!g?.diventa) return
    const stimatori = g.chiStima === 'chi' ? f.chi : f.a
    const nuovi = stimatori.filter((p) => this.regole(p)['tratti.cambiano'] !== false && this.giornale.conosce(p, f.codice))
      .map((p) => this.fattoTratto(p, g.diventa!.tratto, f.quando, { giorni: g.diventa!.giorni || undefined, per: f.codice }))
    if (nuovi.length) this.giornale.scriviTanti(nuovi)
  }
}

// ---------- tratti ----------
interface Effetti { positivi: number; negativi: number; tutti: number; temi: Record<string, number>; giorni?: number; negativiMai: boolean; positiviMai: boolean }

/** Gli effetti di più tratti insieme: i moltiplicatori si moltiplicano, la memoria più corta vince, «mai» vince su tutto. */
function unisci(tutti: EffettiTratto[]): Effetti {
  const e: Effetti = { positivi: 1, negativi: 1, tutti: 1, temi: {}, negativiMai: false, positiviMai: false }
  for (const t of tutti) {
    e.positivi *= t.positivi ?? 1
    e.negativi *= t.negativi ?? 1
    e.tutti *= t.tutti ?? 1
    for (const [k, x] of Object.entries(t.temi ?? {})) e.temi[k] = (e.temi[k] ?? 1) * x
    if (t.memoria?.giorni != null) e.giorni = Math.min(e.giorni ?? Infinity, t.memoria.giorni)
    if (t.memoria?.negativi === 'mai') e.negativiMai = true
    if (t.memoria?.positivi === 'mai') e.positiviMai = true
  }
  return e
}

/** Quanto si somigliano due persone: +1 per ogni coppia di tratti uguali o simili, −1 per ogni coppia opposta. */
export function somiglianza(a: Tratto[], b: Tratto[]): number {
  let s = 0
  for (const x of a) for (const y of b) {
    if (x.id === y.id || x.simili?.includes(y.id) || y.simili?.includes(x.id)) s++
    else if (x.opposti?.includes(y.id) || y.opposti?.includes(x.id)) s--
  }
  return s
}
