// IL MOTORE POLITICO E DELLE FAZIONI (capannone, filone E del piano; regole decise da Nico il 17/12/2026 in SCHEDA.md).
// Tappa 1: fazioni, membri coi ranghi e stima della fazione come «persona collettiva». Niente tabelle sue: nascita,
// ingressi, cambi di rango e uscite sono fatti sul giornale, così l'Annulla vale per tutto. La stima la calcola il motore
// delle relazioni (stesso codice), con la quota per rango al posto della quota del legame.

import { registraMotore } from '../../../../server/porta.ts'
import type { Fatto, FattoLeggero, FattoNuovo, Origine } from '../../forme/fatti.ts'
import type { Fazione, FazioneNuova, FazionePerGiocatori, Membro, Rango, Segretezza, ValoriPolitica } from '../../forme/politica.ts'
import type { Stima, ValoriRelazioni } from '../../forme/relazioni.ts'
import type { Giornale } from '../giornale/giornale.ts'
import { LEGAME, Relazioni, valoriBase as baseRelazioni } from '../relazioni/relazioni.ts'

/** I ranghi dal più alto (domanda 1, Nico 17/12: capo pieno, dignitario metà, membro un quarto). */
export const RANGHI: readonly Rango[] = ['capo', 'dignitario', 'membro', 'affiliato']
const SEGRETEZZE: readonly Segretezza[] = ['pubblica', 'discreta', 'segreta']

/** L'albero delle regole nella matrioska del nucleo (motore «politica»). */
export const ALBERO_POLITICA = {
  _nome: 'Politica e fazioni',
  acceso: true,
  // quanto pesa sulla fazione un fatto toccato a un suo membro, per rango (Nico 17/12; affiliato da tarare)
  ranghi: { _nome: 'Peso dei membri per rango', capo: 1, dignitario: 0.5, membro: 0.25, affiliato: 0.1 },
  // PNG legati a quest o eventi (Nico 17/12): invece di morire scompaiono; chi «muore» spesso si segnala al master
  immortali: { _nome: 'PNG legati alla storia', scompare: 30 },
  anomalia: { _nome: 'Morti ripetute da segnalare', volte: 3, giorni: 365 },
  // card solo per i cambi grossi (Nico 17/12): la morte del reggente fuori dalla storia
  conferma: { _nome: 'Cosa chiede conferma', reggente: true },
  // mosse delle fazioni (tappa 5, Nico 17/12): una a settimana, impatto moderato per cominciare, grosse con card
  mosse: { _nome: 'Mosse delle fazioni', acceso: true, giorni: 7, rotazione: true, impatto: 1, scoperta: 0.5 },
  // beni ed eserciti (tappa 6, idea di Nico 17/12): i beni rendono oro ogni settimana; il mantenimento dei soldati è
  // soldati × costoSoldato × e^(k × soldati / abitanti tenuti), così cresce in modo esponenziale e fa da tetto naturale
  patrimoni: {
    _nome: 'Beni ed eserciti',
    acceso: true,
    giorni: 7,
    rotazione: true,
    costoSoldato: 1,
    k: 20,
    reclutamento: 5,
    recluta: 0.01,
    riserva: 4,
    diserzione: 0.2,
    margine: 0.3,
    abitantiMinimi: 50,
    scalaOro: 400,
    scalaSoldati: 60,
    oroPerPunto: 10,
    soldatiPerPunto: 2,
  },
  // influenza sulle aree (tappa 4): controlla chi supera la soglia con un margine sulla seconda, altrimenti è contesa
  influenza: { _nome: 'Influenza e controllo', soglia: 50, margine: 15 },
  // le casate (tappa 3, Nico 17/12): prima storia e lore, il seme genera ciò che manca; 3 generazioni di avi per le
  // maggiori, 1 per le minori (domanda 4); titoli sopra i ranghi dei mestieri (domanda 8). Numeri da tarare sul banco.
  casate: {
    _nome: 'Casate e genealogie',
    abitanti: 250,
    maggiori: 0.34,
    generazioni: { _nome: 'Generazioni di avi', maggiore: 3, minore: 1 },
    linea: 'maschile',
    cadetti: 0.5,
    imprese: 0.3,
    macchie: 0.15,
    rangoNobile: 6,
    // casate vive (Nico 17/12 domanda 6A, stile Crusader Kings): eventi una volta per stagione; nascite e morti di chi non
    // è capo partono da sole, morte del capo e matrimoni fra casate restano proposte con card (2B: card solo per i grossi)
    vive: {
      _nome: 'Casate vive',
      acceso: true,
      stagione: 91,
      nascita: 0.15,
      fertile: 45,
      vecchiaia: 60,
      morte: 0.03,
      matrimonio: 0.2,
      tratti: 0.25,
    },
  },
}
export const PROFILI_POLITICA = [
  { codice: 'politica-spento', nome: 'Spento', blocco: '', descrizione: 'Fazioni e membri restano scritti, ma nessuna stima delle fazioni.', valori: { acceso: false } },
  { codice: 'politica-fermo', nome: 'Fermo', blocco: '', descrizione: 'Fazioni, ranghi e stime; si muovono solo con la storia e la mano del master.', valori: { 'casate.vive.acceso': false, 'mosse.acceso': false, 'patrimoni.acceso': false } },
  { codice: 'politica-vivo', nome: 'Vivo', blocco: '', descrizione: 'Come Fermo, più le mosse delle fazioni e il bilancio di beni ed eserciti a settimana, e le casate vive a stagione.', valori: {} },
]

let iscritto = false
/** Iscrive il motore al nucleo dalla porta (una volta per processo). */
export function iscriviPolitica(): void {
  if (iscritto) return
  registraMotore({ id: 'politica', nome: 'Politica e fazioni', famiglia: 'simulazione', albero: ALBERO_POLITICA, profili: PROFILI_POLITICA })
  iscritto = true
}

/** I valori di base dell'albero, spianati («blocco.voce»). */
export function valoriBase(o: Record<string, unknown> = ALBERO_POLITICA, pre = ''): ValoriPolitica {
  const out: ValoriPolitica = {}
  for (const [k, v] of Object.entries(o)) {
    if (k.startsWith('_')) continue
    const p = pre ? `${pre}.${k}` : k
    if (v && typeof v === 'object' && !Array.isArray(v)) Object.assign(out, valoriBase(v as Record<string, unknown>, p))
    else out[p] = v
  }
  return out
}

// ---------- generi propri del motore ----------
export const FAZIONE = 'fazione'
export const USCITA = 'fazione-uscita'
/** Il tipo del legame persona → fazione: «fazione-capo», «fazione-membro»… */
export const tipoDi = (r: Rango) => `fazione-${r}`
const rangoDi = (tipo: unknown): Rango | null => {
  const r = typeof tipo === 'string' && tipo.startsWith('fazione-') ? tipo.slice(8) : ''
  return (RANGHI as readonly string[]).includes(r) ? (r as Rango) : null
}
const CODICE_FAZIONE = /^FZ-[A-Za-z0-9_.-]{1,36}$/
const MAX_COPPIE = 5000
const num = (v: unknown, d: number) => (typeof v === 'number' && Number.isFinite(v) ? v : d)

export interface OpzioniPolitica {
  /** Le regole del motore per una fazione (matrioska del nucleo con i ritocchi della sua scheda). */
  regole?: (fazione: string) => ValoriPolitica
  /** Le regole delle relazioni della campagna (pesi dei fatti, tratti…): la fazione stima con le stesse. */
  regoleRelazioni?: (persona: string) => ValoriRelazioni
  /** Il nome con cui il motore firma i fatti che scrive. */
  da?: string
}

export class Politica {
  readonly giornale: Giornale
  private regole: (fazione: string) => ValoriPolitica
  private firma: string
  private tutte = new Map<string, Fazione>()
  /** fazione → persona → membro */
  private dentro = new Map<string, Map<string, Membro>>()
  /** persona → fazioni di cui fa parte */
  private di = new Map<string, Set<string>>()
  /** fatto «legame» → membro (per l'Annulla) */
  private perFatto = new Map<string, Membro>()
  /** Le stime delle fazioni: il motore delle relazioni, con le quote per rango e senza tratti che cambiano. */
  private stime: Relazioni
  private smetti: () => void

  constructor(giornale: Giornale, o: OpzioniPolitica = {}) {
    this.giornale = giornale
    const base = valoriBase()
    this.regole = o.regole ?? (() => base)
    this.firma = o.da ?? 'politica'
    const rel = o.regoleRelazioni ?? (() => baseRelazioni())
    // la fazione sa ciò che sanno i suoi membri (persona collettiva): invece di scrivere una conoscenza per ogni fatto,
    // le relazioni leggono i fatti dell'altra persona e tengono quelli che un membro sa (lettura veloce per coppia)
    const vista = new Proxy(giornale, {
      get: (t, k) => {
        if (k === 'conosciuti') return (persona: string, limite = 1000, con?: string) => this.conosciuti(persona, limite, con)
        const v = Reflect.get(t, k, t)
        return typeof v === 'function' ? v.bind(t) : v
      },
    })
    this.stime = new Relazioni(vista, {
      da: `${this.firma}-stime`,
      memoria: false, // legge dalla vista qui sopra (fazione = i suoi membri)
      regole: (p) => {
        const v = this.regole(p)
        const quote: ValoriRelazioni = {}
        for (const r of RANGHI) quote[`legami.${tipoDi(r)}`] = Math.max(0, Math.min(1, num(v[`ranghi.${r}`], 0)))
        // i tratti che cambiano li scrive già il motore delle relazioni delle persone: qui mai, per non scriverli due volte
        // la memoria è quella delle relazioni: la fazione ricorda ciò che ricordano i suoi membri
        return { ...rel(p), ...quote, acceso: v.acceso !== false, 'tratti.cambiano': false }
      },
    })
    for (const f of giornale.leggi({ generi: [FAZIONE, LEGAME, USCITA], limite: 100_000 }).reverse()) this.tieni(f)
    this.smetti = giornale.ascolta(this.firma, '*', (f, cosa) => this.alFatto(f, cosa))
  }

  /** Smette di ascoltare il giornale (il giornale resta aperto: è di tutti). */
  chiudi(): void { this.smetti(); this.stime.chiudi() }

  // ---------- scrivere ----------

  /** Il fatto di nascita di una fazione, pronto da scrivere (anche in una transazione sola con altri fatti). */
  fattoFazione(n: FazioneNuova, quando: number, origine: Origine = 'motore', per?: string): FattoNuovo {
    if (!CODICE_FAZIONE.test(n.codice)) throw new Error(`Codice di fazione non valido: ${n.codice} (vuole FZ-…)`)
    if (this.tutte.has(n.codice)) throw new Error(`La fazione ${n.codice} esiste già`)
    const nome = n.nome?.trim(), tipo = n.tipo?.trim()
    if (!nome || !tipo) throw new Error('Una fazione vuole un nome e un tipo')
    const segretezza = n.segretezza ?? 'pubblica'
    if (!SEGRETEZZE.includes(segretezza)) throw new Error(`Segretezza sconosciuta: ${segretezza}`)
    const dati: Record<string, string> = { nome: nome.slice(0, 120), tipo: tipo.slice(0, 40), segretezza }
    if (n.sede) dati.sede = n.sede
    if (per) dati.per = per
    return { genere: FAZIONE, chi: [n.codice], quando, dove: n.sede, segreto: segretezza !== 'pubblica', origine, da: this.firma, dati }
  }
  fonda(n: FazioneNuova, quando: number, origine: Origine = 'motore'): Fazione {
    this.giornale.scrivi(this.fattoFazione(n, quando, origine))
    return this.tutte.get(n.codice)!
  }

  /**
   * Una persona entra in una fazione col suo rango, o cambia rango se c'è già. Il capo è uno solo: chi lo era diventa
   * dignitario, nella stessa transazione.
   */
  entra(persona: string, fazione: string, rango: Rango, quando: number, origine: Origine = 'motore', per?: string): Membro {
    if (!this.tutte.has(fazione)) throw new Error(`Fazione sconosciuta: ${fazione}`)
    if (!RANGHI.includes(rango)) throw new Error(`Rango sconosciuto: ${rango}`)
    if (persona === fazione) throw new Error('Una fazione non entra in sé stessa')
    const ora = this.dentro.get(fazione)?.get(persona)
    if (ora?.rango === rango) return ora
    const vecchio = rango === 'capo' ? this.capo(fazione) : null
    const nuovi: FattoNuovo[] = []
    if (vecchio && vecchio.persona !== persona) nuovi.push(this.legame(vecchio.persona, fazione, 'dignitario', quando, origine, vecchio.fatto))
    nuovi.push(this.legame(persona, fazione, rango, quando, origine, ora?.fatto, per))
    // il legame vecchio si chiude dopo: chi cambia rango non resta mai fuori nemmeno per un attimo
    const prima = [vecchio && vecchio.persona !== persona ? vecchio.fatto : null, ora?.fatto ?? null].filter((x): x is string => !!x)
    this.giornale.scriviTanti(nuovi)
    for (const c of prima) this.giornale.annulla(c, 'cambio di rango')
    return this.dentro.get(fazione)!.get(persona)!
  }

  /** Una persona lascia la fazione (o ne è cacciata): resta il fatto dell'uscita, il legame si chiude. */
  esce(persona: string, fazione: string, quando: number, o: { cacciato?: boolean; morte?: boolean; per?: string; origine?: Origine } = {}): Fatto {
    return this.giornale.scrivi(this.fattoUscita(persona, fazione, quando, o))
  }
  /** Il fatto dell'uscita, pronto da scrivere; «per» è il fatto che l'ha causata (una morte): annullato lui, si torna dentro. */
  fattoUscita(persona: string, fazione: string, quando: number, o: { cacciato?: boolean; morte?: boolean; per?: string; origine?: Origine } = {}): FattoNuovo {
    const m = this.dentro.get(fazione)?.get(persona)
    if (!m) throw new Error(`${persona} non è nella fazione ${fazione}`)
    const dati: Record<string, string> = { legame: m.fatto, rango: m.rango, motivo: o.morte ? 'morte' : o.cacciato ? 'cacciato' : 'uscita' }
    if (o.per) dati.per = o.per
    return { genere: USCITA, chi: [persona], a: [fazione], quando, origine: o.origine ?? 'motore', da: this.firma, dati }
  }

  /** Una persona viene a sapere che la fazione esiste (conoscenza comune proposta al master, indagini, voci). */
  faConoscere(persona: string, fazione: string, quando: number, fonte: string): boolean {
    const f = this.tutte.get(fazione)
    if (!f) throw new Error(`Fazione sconosciuta: ${fazione}`)
    return this.giornale.impara(persona, f.fatto, quando, fonte)
  }

  /** Il ritocco del master sulla stima della fazione (veloce o permanente): come per le persone. */
  ritocca(fazione: string, verso: string, punti: number, quando: number, o: { veloce?: boolean; motivo?: string } = {}): Fatto {
    if (!this.tutte.has(fazione)) throw new Error(`Fazione sconosciuta: ${fazione}`)
    return this.stime.ritocca(fazione, verso, punti, quando, o)
  }

  // ---------- leggere ----------

  /** Le regole del motore valide per una fazione ('' = quelle della campagna). */
  regoleDi(fazione: string): ValoriPolitica { return this.regole(fazione) }
  fazione(codice: string): Fazione | null { return this.tutte.get(codice) ?? null }
  fazioni(): Fazione[] { return [...this.tutte.values()].sort((a, b) => (a.codice < b.codice ? -1 : 1)) }
  membri(fazione: string): Membro[] {
    return [...(this.dentro.get(fazione)?.values() ?? [])].sort((a, b) => RANGHI.indexOf(a.rango) - RANGHI.indexOf(b.rango) || (a.persona < b.persona ? -1 : 1))
  }
  capo(fazione: string): Membro | null { return this.membri(fazione).find((m) => m.rango === 'capo') ?? null }
  rango(persona: string, fazione: string): Rango | null { return this.dentro.get(fazione)?.get(persona)?.rango ?? null }
  fazioniDi(persona: string): Membro[] {
    return [...(this.di.get(persona) ?? [])].map((f) => this.dentro.get(f)!.get(persona)!).sort((a, b) => (a.fazione < b.fazione ? -1 : 1))
  }

  /** Se una persona sa che la fazione esiste: pubblica, ne fa parte, o ne conosce la nascita. */
  conosce(persona: string, fazione: string): boolean {
    const f = this.tutte.get(fazione)
    if (!f) return false
    return f.segretezza === 'pubblica' || persona === fazione || this.di.get(persona)?.has(fazione) === true || this.giornale.conosce(persona, f.fatto)
  }

  /** La stima della fazione (persona collettiva) verso una persona o un'altra fazione, coi motivi. */
  stimaVerso(fazione: string, verso: string, adesso: number): Stima {
    if (!this.tutte.has(fazione)) throw new Error(`Fazione sconosciuta: ${fazione}`)
    return this.stime.stimaVerso(fazione, verso, adesso)
  }
  almeno(fazione: string, verso: string, gradino: string, adesso: number): boolean {
    return this.stime.almeno(fazione, verso, gradino, adesso)
  }

  /** Quello che vede un giocatore (Nico 17/12, domanda 7): solo le fazioni che conosce, con la parola del gradino. */
  perGiocatori(persona: string, adesso: number): FazionePerGiocatori[] {
    return this.fazioni().filter((f) => this.conosce(persona, f.codice)).map((f) => ({
      codice: f.codice, nome: f.nome, tipo: f.tipo, gradino: this.stime.stimaVerso(f.codice, persona, adesso).gradino, rango: this.rango(persona, f.codice),
    }))
  }

  /**
   * Se la fazione sa un fatto: c'era lei stessa (chi, testimone, o l'ha subito se non è segreto), oppure c'era un suo
   * membro di adesso. Spenta, sa solo ciò che ha vissuto lei.
   */
  sa(fazione: string, f: Fatto): boolean {
    if (f.annullato) return false
    if (f.chi.includes(fazione) || f.testimoni.includes(fazione) || (!f.segreto && f.a.includes(fazione))) return true
    const membri = this.dentro.get(fazione)
    if (!membri?.size || this.regole(fazione).acceso === false) return false
    const c = (v: string[]) => v.some((p) => membri.has(p))
    return c(f.chi) || c(f.testimoni) || (!f.segreto && c(f.a))
  }

  /** Come «sa», su una riga leggera del giornale (mai annullata). */
  private saLeggero(fazione: string, f: FattoLeggero): boolean {
    if (f.chi.includes(fazione) || f.testimoni.includes(fazione) || (!f.segreto && f.a.includes(fazione))) return true
    const membri = this.dentro.get(fazione)
    if (!membri?.size || this.regole(fazione).acceso === false) return false
    const c = (v: string[]) => v.some((p) => membri.has(p))
    return c(f.chi) || c(f.testimoni) || (!f.segreto && c(f.a))
  }

  /** I fatti che una fazione sa (per le relazioni); per una persona, quelli del giornale. */
  private conosciuti(persona: string, limite: number, con?: string): Fatto[] {
    if (!this.tutte.has(persona) || !con) return this.giornale.conosciuti(persona, limite, con)
    // la stima va verso chi ha fatto il fatto, o verso chi l'ha subito per i pochi generi «al contrario» (ritocchi
    // compresi): si leggono solo quelle righe della persona, non i fatti in cui era testimone. Una coppia già letta non
    // rilegge il giornale: i fatti nuovi glieli aggiunge l'ascolto (memoria delle coppie, che perde una coppia quando un
    // Annulla tocca un suo fatto e tutte quelle di una fazione quando cambiano i suoi membri).
    const chiave = `${persona}>${con}`
    let c = this.coppie.get(chiave)
    if (c) { this.coppie.delete(chiave); this.coppie.set(chiave, c) } else {
      const alContrario = this.alContrario ??= [...this.stime.generi.values()].filter((g) => g.chiStima === 'chi').map((g) => g.id)
      // la seconda lettura solo per chi ha subito almeno uno di quei fatti (sono pochi: lo si sa dall'ascolto)
      // prima le righe leggere (senza dati): si tengono quelle che la fazione sa, poi si prendono intere solo quelle
      const righe = [...this.giornale.leggeri({ persona: con, ruolo: 'chi', limite: 100_000 }), ...(this.subiti().has(con) ? this.giornale.leggeri({ persona: con, ruolo: 'a', generi: alContrario, limite: 100_000 }) : [])]
      const visti = new Set<string>()
      const saputi = righe.filter((f) => !visti.has(f.codice) && !!visti.add(f.codice) && this.saLeggero(persona, f)).sort((a, b) => b.quando - a.quando || Number(b.codice.slice(3)) - Number(a.codice.slice(3)))
      const fatti = this.giornale.fatti(saputi.map((f) => f.codice))
      c = { fatti, codici: new Set(fatti.map((f) => f.codice)) }
      this.coppie.set(chiave, c)
      ;(this.perCon.get(con) ?? this.perCon.set(con, new Set()).get(con)!).add(chiave)
      if (this.coppie.size > MAX_COPPIE) this.scorda(this.coppie.keys().next().value!)
    }
    return c.fatti.length > limite ? c.fatti.slice(0, limite) : c.fatti
  }
  private coppie = new Map<string, { fatti: Fatto[]; codici: Set<string> }>()
  /** persona stimata → chiavi delle coppie che la leggono (per l'ascolto) */
  private perCon = new Map<string, Set<string>>()
  private alContrario: string[] | null = null
  /** chi ha subito almeno un fatto dei generi «al contrario» (riletto una volta, poi tenuto dall'ascolto) */
  private subitiDa: Set<string> | null = null
  private subiti(): Set<string> {
    if (!this.subitiDa) {
      const alContrario = this.alContrario ??= [...this.stime.generi.values()].filter((g) => g.chiStima === 'chi').map((g) => g.id)
      this.subitiDa = new Set(this.giornale.leggi({ generi: alContrario, limite: 100_000 }).flatMap((f) => f.a))
    }
    return this.subitiDa
  }
  /** Un fatto nuovo entra nelle coppie già lette che lo riguardano, se la fazione lo sa. */
  private aggiungi(f: Fatto): void {
    if (this.subitiDa && this.alContrario?.includes(f.genere)) for (const x of f.a) this.subitiDa.add(x)
    if (!this.coppie.size) return
    const chi = this.alContrario?.includes(f.genere) ? [...f.chi, ...f.a] : f.chi
    for (const x of chi) for (const k of this.perCon.get(x) ?? []) {
      const c = this.coppie.get(k)
      if (!c || c.codici.has(f.codice) || !this.sa(k.slice(0, k.indexOf('>')), f)) continue
      c.fatti.unshift(f)
      c.codici.add(f.codice)
    }
  }
  private scorda(chiave: string): void {
    this.coppie.delete(chiave)
    this.perCon.get(chiave.slice(chiave.indexOf('>') + 1))?.delete(chiave)
  }
  private dimentica(f: Fatto): void {
    if (f.genere === FAZIONE || f.genere === LEGAME || f.genere === USCITA) { for (const x of [...f.chi, ...f.a]) if (this.tutte.has(x)) this.svuota(x); if (f.genere === FAZIONE) this.svuota() }
    for (const [k, c] of this.coppie) if (c.codici.has(f.codice)) this.scorda(k)
  }
  private svuota(fazione?: string): void {
    if (!fazione) { this.coppie.clear(); this.perCon.clear(); return }
    for (const k of [...this.coppie.keys()]) if (k.startsWith(`${fazione}>`)) this.scorda(k)
  }


  // ---------- ascoltare il giornale ----------

  private legame(persona: string, fazione: string, rango: Rango, quando: number, origine: Origine, prima?: string, per?: string): FattoNuovo {
    const dati: Record<string, string> = { tipo: tipoDi(rango) }
    if (prima) dati.prima = prima
    if (per) dati.per = per
    return { genere: LEGAME, chi: [persona], a: [fazione], quando, origine, da: this.firma, dati }
  }

  private tieni(f: Fatto): void {
    if (f.genere === FAZIONE) {
      const c = f.chi[0]
      this.tutte.set(c, {
        codice: c, nome: String(f.dati.nome), tipo: String(f.dati.tipo), segretezza: (f.dati.segretezza as Segretezza) ?? 'pubblica',
        sede: typeof f.dati.sede === 'string' ? f.dati.sede : null, fatto: f.codice, dal: f.quando,
      })
      if (!this.dentro.has(c)) this.dentro.set(c, new Map())
    } else if (f.genere === LEGAME) {
      const rango = rangoDi(f.dati.tipo), persona = f.chi[0], fazione = f.a[0]
      if (!rango || !persona || !this.tutte.has(fazione)) return
      const m: Membro = { persona, fazione, rango, fatto: f.codice, dal: f.quando }
      this.dentro.get(fazione)!.set(persona, m)
      ;(this.di.get(persona) ?? this.di.set(persona, new Set()).get(persona)!).add(fazione)
      this.perFatto.set(f.codice, m)
    } else if (f.genere === USCITA) {
      const l = String(f.dati.legame ?? '')
      if (this.perFatto.has(l)) this.togliMembro(l)
    }
  }

  private togliMembro(legame: string): void {
    const m = this.perFatto.get(legame)
    if (!m) return
    this.perFatto.delete(legame)
    const ora = this.dentro.get(m.fazione)?.get(m.persona)
    if (ora?.fatto !== legame) return // c'è già un legame nuovo (cambio di rango)
    this.dentro.get(m.fazione)!.delete(m.persona)
    this.di.get(m.persona)?.delete(m.fazione)
  }

  private alFatto(f: Fatto, cosa: 'scritto' | 'annullato'): void {
    // annullato un fatto: si tolgono solo le coppie che lo avevano letto (o tutte, se toccava i membri di una fazione)
    if (cosa === 'annullato') this.dimentica(f)
    else {
      if (f.genere === LEGAME || f.genere === USCITA) for (const x of [...f.chi, ...f.a]) if (this.tutte.has(x)) this.svuota(x)
      this.aggiungi(f)
    }
    if (cosa === 'annullato') {
      if (f.genere === FAZIONE) {
        // una fazione annullata non è mai esistita: via i suoi membri
        for (const m of this.membri(f.chi[0])) this.togliMembro(m.fatto)
        this.tutte.delete(f.chi[0]); this.dentro.delete(f.chi[0])
      } else if (f.genere === LEGAME && this.perFatto.has(f.codice)) {
        this.togliMembro(f.codice)
        // annullato un cambio di rango: torna il rango di prima (se quel legame era stato chiuso dal cambio)
        const prima = typeof f.dati.prima === 'string' ? this.giornale.fatto(f.dati.prima) : null
        const rango = prima?.annullato ? rangoDi(prima.dati.tipo) : null
        if (prima && rango && this.tutte.has(prima.a[0]) && !this.dentro.get(prima.a[0])?.has(prima.chi[0])) this.entra(prima.chi[0], prima.a[0], rango, f.quando, 'motore')
      } else if (f.genere === USCITA) {
        // annullata l'uscita, la persona torna dentro col rango di prima (legame nuovo: l'Annulla non si annulla)
        const persona = f.chi[0], fazione = f.a[0], rango = rangoDi(`fazione-${f.dati.rango}`)
        // con entra: se nel frattempo c'è un altro capo, torna dignitario (il capo è uno solo)
        if (rango && this.tutte.has(fazione) && !this.dentro.get(fazione)?.has(persona)) this.entra(persona, fazione, rango, f.quando, 'motore')
      }
      return
    }
    if (f.genere === FAZIONE || f.genere === LEGAME) { this.tieni(f); return }
    if (f.genere === USCITA) {
      const l = String(f.dati.legame ?? '')
      this.tieni(f)
      if (l && !this.giornale.fatto(l)?.annullato) this.giornale.annulla(l, f.dati.motivo === 'cacciato' ? 'cacciato dalla fazione' : f.dati.motivo === 'morte' ? 'morto' : 'uscito dalla fazione')
      return
    }
  }
}
