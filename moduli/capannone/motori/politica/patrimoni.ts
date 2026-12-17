// I BENI E GLI ESERCITI DELLE FAZIONI (capannone, motore politico tappa 6; idea di Nico del 17/12/2026, regole in
// SCHEDA.md). Le fazioni (casate comprese) possiedono beni produttivi e commerciali che rendono oro ogni settimana; con
// l'oro tengono un corpo armato. Il mantenimento dei soldati cresce in modo ESPONENZIALE con la loro parte sugli abitanti
// che la fazione tiene (mantenimento = soldati × costo × e^(k × soldati / abitanti)): oltre una certa misura nessuno
// riesce a pagarli, così nessuna fazione soverchia gli equilibri (tetto naturale, nessun limite scritto).
// Tutto è un fatto del giornale: beni comprati o ceduti, versamenti, arruolamenti, il bilancio della settimana. Le
// ricchezze e le forze 0-100 che usano le mosse (tappa 5) nascono da qui: oro e soldati, su una curva che si satura.

import type { Fatto, Origine } from '../../forme/fatti.ts'
import type { Giornale } from '../giornale/giornale.ts'
import { dado, figlio } from '../../banco/seme.ts'
import type { Politica } from './politica.ts'
import type { Governi } from './governi.ts'
import type { Influenza } from './influenza.ts'
import CATALOGO from './beni.json' with { type: 'json' }

export const BENE = 'bene'
export const CEDUTO = 'bene-ceduto'
export const TESORO = 'tesoro'
export const ESERCITO = 'esercito'
export const BILANCIO = 'bilancio'
export const SETTIMANA = 'bilancio-settimana'
/** Il genere delle risorse scritte dalle mosse (tappa 5): qui diventano oro e soldati. */
const RISORSA = 'risorsa'
const PROPRI = [BENE, CEDUTO, TESORO, ESERCITO, BILANCIO, SETTIMANA]
const GIORNO = 1440
const num = (v: unknown, d: number) => (typeof v === 'number' && Number.isFinite(v) ? v : d)

export interface TipoBene {
  id: string; nome: string; genere: 'produttivo' | 'commerciale'; costo: number; resa: number; spesa: number
  merce?: string; pezzi?: number; controllo?: boolean; attitudini: string[]
}
export interface CatalogoBeni { beni: TipoBene[] }
export interface Bene { codice: string; fazione: string; tipo: string; nome: string; area: string | null; resa: number; spesa: number; quando: number }
export interface Bilancio { fazione: string; entrate: number; spese: number; mantenimento: number; netto: number; oro: number; soldati: number; quando: number }

export interface OpzioniPatrimoni {
  influenza: Influenza
  governi?: Governi
  seme: number
  /** Le aree dell'Atlante in cui le fazioni hanno influenza. */
  aree: () => string[]
  /** Gli abitanti di un'area (dall'Atlante o dalla popolazione). */
  abitanti: (area: string) => number
  /** Il prezzo di una merce in un'area, dal mercato; senza, i beni rendono la resa fissa del catalogo. */
  prezzo?: (area: string, merce: string, adesso: number) => number | null
  /** Le attitudini di una fazione (dalle mosse); senza, nessuna preferenza. */
  attitudini?: (fazione: string) => string[]
  catalogo?: CatalogoBeni
  da?: string
}

export class Patrimoni {
  readonly giornale: Giornale
  readonly politica: Politica
  readonly catalogo: CatalogoBeni
  private o: OpzioniPatrimoni
  private seme: number
  private firma: string
  private perId: Map<string, TipoBene>
  private ultima = -1
  /** Per fazione, in ordine di scrittura, i fatti che muovono oro e soldati. */
  private movimenti = new Map<string, Fatto[]>()
  private posseduti = new Map<string, Fatto>()
  private ceduti = new Map<string, string>()
  private nati = new Map<string, string[]>()
  private memo = new Map<string, { oro: number; soldati: number }>()
  private smetti: () => void

  constructor(politica: Politica, o: OpzioniPatrimoni) {
    this.politica = politica
    this.giornale = politica.giornale
    this.o = o
    this.catalogo = o.catalogo ?? (CATALOGO as CatalogoBeni)
    this.perId = new Map(this.catalogo.beni.map((b) => [b.id, b]))
    this.seme = o.seme >>> 0
    this.firma = o.da ?? 'politica-patrimoni'
    for (const f of this.giornale.leggi({ generi: [...PROPRI, RISORSA], limite: 1_000_000 }).reverse()) this.tieni(f)
    for (const f of this.giornale.leggi({ generi: [SETTIMANA], annullati: true, limite: 1 })) this.ultima = Math.max(this.ultima, num(f.dati.settimana, -1))
    this.smetti = this.giornale.ascolta(this.firma, '*', (f, cosa) => this.alFatto(f, cosa))
  }

  chiudi(): void { this.smetti() }

  private regola(k: string, d: number): number { return num(this.politica.regoleDi('')[`patrimoni.${k}`], d) }
  private tipo(id: string): TipoBene { const t = this.perId.get(id); if (!t) throw new Error(`Bene sconosciuto: ${id}`); return t }

  // ---------- quello che una fazione ha ----------

  /** I beni di una fazione (quelli non ceduti). */
  beni(fazione: string): Bene[] {
    const out: Bene[] = []
    for (const f of this.posseduti.values()) {
      if (f.chi[0] !== fazione || this.ceduti.has(f.codice)) continue
      const t = this.perId.get(String(f.dati.tipo))
      if (!t) continue
      out.push({ codice: f.codice, fazione, tipo: t.id, nome: t.nome, area: f.dove, resa: t.resa, spesa: t.spesa, quando: f.quando })
    }
    return out
  }

  /** Gli abitanti che una fazione «tiene»: quelli di ogni area pesati dalla sua influenza (almeno patrimoni.abitantiMinimi). */
  abitantiDi(fazione: string): number {
    let n = 0
    for (const a of this.o.aree()) { const v = this.o.influenza.valore(fazione, a); if (v > 0) n += this.o.abitanti(a) * v / 100 }
    return Math.max(this.regola('abitantiMinimi', 50), Math.round(n))
  }

  /** Oro e soldati di una fazione: la partenza dal seme più tutti i movimenti scritti. */
  private conto(fazione: string): { oro: number; soldati: number } {
    const m = this.memo.get(fazione)
    if (m) return m
    let oro = 50 + (figlio(this.seme, `oro/${fazione}`) % 251)
    let soldati = 0
    const oroPunto = this.regola('oroPerPunto', 10), soldatiPunto = this.regola('soldatiPerPunto', 2)
    const scalaOro = this.regola('scalaOro', 400), scalaSoldati = this.regola('scalaSoldati', 60)
    for (const f of this.movimenti.get(fazione) ?? []) {
      if (f.genere === TESORO || f.genere === BILANCIO) oro += num(f.dati.oro, 0)
      else if (f.genere === ESERCITO) soldati = Math.max(0, soldati + num(f.dati.soldati, 0))
      else if (f.genere === RISORSA) {
        // le mosse spostano ricchezza e forza a punti: qui diventano oro e soldati; un valore fissato dal master li fissa
        if (typeof f.dati.ricchezzaValore === 'number') oro = inverso(f.dati.ricchezzaValore, scalaOro)
        else oro += num(f.dati.ricchezza, 0) * oroPunto
        if (typeof f.dati.forzaValore === 'number') soldati = Math.round(inverso(f.dati.forzaValore, scalaSoldati))
        else soldati = Math.max(0, soldati + Math.round(num(f.dati.forza, 0) * soldatiPunto))
      }
    }
    const c = { oro: Math.round(oro), soldati }
    this.memo.set(fazione, c)
    return c
  }
  oro(fazione: string): number { return this.conto(fazione).oro }
  soldati(fazione: string): number { return this.conto(fazione).soldati }

  /** Il mantenimento a settimana di un corpo armato: soldati × costo × e^(k × soldati / abitanti). */
  mantenimento(fazione: string, soldati = this.soldati(fazione)): number {
    if (soldati <= 0) return 0
    const k = this.regola('k', 20), costo = this.regola('costoSoldato', 1)
    return Math.round(soldati * costo * Math.exp(k * soldati / this.abitantiDi(fazione)))
  }

  /** Quanti soldati una fazione può pagare con le sue entrate nette dei beni (il tetto naturale, per il master). */
  tetto(fazione: string, adesso: number): number {
    const { entrate, spese } = this.entrate(fazione, adesso)
    const libero = entrate - spese
    let lo = 0, hi = Math.max(1, this.abitantiDi(fazione))
    while (lo < hi) { const m = Math.ceil((lo + hi) / 2); if (this.mantenimento(fazione, m) <= libero) lo = m; else hi = m - 1 }
    return lo
  }

  /** Le entrate e le spese dei beni in una settimana; col mercato i produttivi vendono al prezzo del luogo. */
  entrate(fazione: string, adesso: number): { entrate: number; spese: number } {
    let entrate = 0, spese = 0
    const margine = this.regola('margine', 0.3)
    for (const b of this.beni(fazione)) {
      const t = this.tipo(b.tipo)
      let resa = t.resa
      if (this.o.prezzo && t.merce && t.pezzi && b.area) { const p = this.o.prezzo(b.area, t.merce, adesso); if (p !== null && p > 0) resa = t.pezzi * p * margine }
      entrate += resa; spese += t.spesa
    }
    return { entrate: Math.round(entrate), spese: Math.round(spese) }
  }

  /** Ricchezza e forza 0-100 per le mosse: oro e soldati su una curva che si satura (1 − e^(−x / scala)). */
  valore(fazione: string, r: 'ricchezza' | 'forza'): number {
    const c = this.conto(fazione)
    const x = r === 'ricchezza' ? c.oro / this.regola('scalaOro', 400) : c.soldati / this.regola('scalaSoldati', 60)
    return Math.max(0, Math.min(100, Math.round(100 * (1 - Math.exp(-Math.max(0, x))))))
  }

  /** L'ultimo bilancio di una fazione (segreto: lo vede il master). */
  bilancio(fazione: string): Bilancio | null {
    const f = [...(this.movimenti.get(fazione) ?? [])].reverse().find((x) => x.genere === BILANCIO)
    if (!f) return null
    return { fazione, entrate: num(f.dati.entrate, 0), spese: num(f.dati.spese, 0), mantenimento: num(f.dati.mantenimento, 0), netto: num(f.dati.oro, 0),
      oro: num(f.dati.dopo, 0), soldati: num(f.dati.soldati, 0), quando: f.quando }
  }

  // ---------- la mano del master, la storia, la lore ----------

  /** Una fazione ottiene un bene (comprato, se gratis non è vero: costa il prezzo del catalogo). Annullabile. */
  acquista(fazione: string, tipo: string, area: string | null, quando: number, o: { origine?: Origine; gratis?: boolean; per?: string } = {}): Fatto {
    if (!this.politica.fazione(fazione)) throw new Error(`Fazione sconosciuta: ${fazione}`)
    const t = this.tipo(tipo)
    const origine = o.origine ?? 'master'
    const f = this.giornale.scrivi({ genere: BENE, chi: [fazione], dove: area ?? undefined, quando, origine, da: this.firma, dati: { tipo: t.id, ...(o.per ? { per: o.per } : {}) } })
    if (!o.gratis) this.giornale.scrivi({ genere: TESORO, chi: [fazione], quando, segreto: true, origine, da: this.firma, dati: { oro: -t.costo, motivo: `compra ${t.nome}`, per: f.codice } })
    return f
  }
  /** Un bene esce dalla fazione (venduto, perso, confiscato); venduto rende metà del costo. */
  cedi(bene: string, quando: number, o: { origine?: Origine; vendi?: boolean; per?: string } = {}): Fatto {
    const b = this.posseduti.get(bene)
    if (!b || this.ceduti.has(bene)) throw new Error(`Bene non posseduto: ${bene}`)
    const t = this.tipo(String(b.dati.tipo))
    const origine = o.origine ?? 'master'
    const f = this.giornale.scrivi({ genere: CEDUTO, chi: [b.chi[0]], dove: b.dove ?? undefined, quando, origine, da: this.firma, dati: { bene, ...(o.per ? { per: o.per } : {}) } })
    if (o.vendi !== false) this.giornale.scrivi({ genere: TESORO, chi: [b.chi[0]], quando, segreto: true, origine, da: this.firma, dati: { oro: Math.round(t.costo / 2), motivo: `vende ${t.nome}`, per: f.codice } })
    return f
  }
  /** Oro versato (positivo) o speso (negativo) fuori dai beni: un tributo, una taglia, un dono. */
  versa(fazione: string, oro: number, quando: number, motivo: string, origine: Origine = 'master', per?: string): Fatto {
    if (!this.politica.fazione(fazione)) throw new Error(`Fazione sconosciuta: ${fazione}`)
    return this.giornale.scrivi({ genere: TESORO, chi: [fazione], quando, segreto: true, origine, da: this.firma, dati: { oro: Math.round(oro), motivo, ...(per ? { per } : {}) } })
  }
  /** Soldati arruolati (positivo) o congedati (negativo). L'arruolamento costa patrimoni.reclutamento a testa se pagato. */
  arruola(fazione: string, soldati: number, quando: number, o: { origine?: Origine; pagato?: boolean; motivo?: string; per?: string } = {}): Fatto {
    if (!this.politica.fazione(fazione)) throw new Error(`Fazione sconosciuta: ${fazione}`)
    const n = Math.round(soldati)
    if (!n) throw new Error('Scrivi quanti soldati (negativo per congedarli)')
    const origine = o.origine ?? 'master'
    const f = this.giornale.scrivi({ genere: ESERCITO, chi: [fazione], quando, segreto: true, origine, da: this.firma, dati: { soldati: n, motivo: o.motivo ?? (n > 0 ? 'arruola' : 'congeda'), ...(o.per ? { per: o.per } : {}) } })
    if (n > 0 && o.pagato) this.giornale.scrivi({ genere: TESORO, chi: [fazione], quando, segreto: true, origine, da: this.firma, dati: { oro: -n * this.regola('reclutamento', 5), motivo: 'arruolamento', per: f.codice } })
    return f
  }

  /**
   * La partenza: alle fazioni senza beni da 1 a 3 beni dal seme, scelti dalle attitudini, dove hanno influenza; a chi non
   * ha mai avuto soldati un corpo armato dallo 0 al 3% degli abitanti che tiene. Storia e lore vengono prima (acquista,
   * arruola): chi ha già beni o soldati resta com'è.
   */
  semina(adesso: number, origine: Origine = 'motore'): number {
    let n = 0
    for (const fz of this.politica.fazioni()) {
      const d = dado(figlio(this.seme, `beni/${fz.codice}`))
      if (!(this.movimenti.get(fz.codice) ?? []).some((f) => f.genere === ESERCITO)) {
        const s = Math.round(this.abitantiDi(fz.codice) * d.intero(0, 30) / 1000)
        if (s > 0) this.arruola(fz.codice, s, adesso, { origine, motivo: 'partenza' })
      }
      if (this.beni(fz.codice).length) continue
      const quanti = d.intero(1, 3)
      for (let i = 0; i < quanti; i++) {
        const t = this.sceglibene(fz.codice, d, Infinity)
        if (!t) break
        this.acquista(fz.codice, t.tipo.id, t.area, adesso, { origine, gratis: true })
        n++
      }
    }
    return n
  }

  private sceglibene(fz: string, d: ReturnType<typeof dado>, oro: number): { tipo: TipoBene; area: string | null } | null {
    const mie = new Set(this.o.attitudini?.(fz) ?? [])
    const presenti = this.o.aree().filter((a) => this.o.influenza.valore(fz, a) > 0)
    const voci = this.catalogo.beni.filter((t) => t.costo <= oro && (!t.controllo || presenti.some((a) => this.o.influenza.controlla(fz, a))))
    if (!voci.length) return null
    const tipo = d.scegli(voci, voci.map((t) => (t.attitudini.some((a) => mie.has(a)) ? 4 : 1)))
    const dove = tipo.controllo ? presenti.filter((a) => this.o.influenza.controlla(fz, a)) : presenti
    return { tipo, area: dove.length ? d.scegli(dove) : null }
  }

  // ---------- la settimana ----------

  /**
   * Il bilancio della settimana per ogni fazione attiva (con un capo vivo): entrate dei beni meno spese e mantenimento.
   * Poi le scelte piccole, che partono da sole: in rosso i soldati disertano (e se non ce ne sono si vende un bene);
   * con l'oro in avanzo le fazioni marziali arruolano finché il mantenimento resta pagabile, le altre comprano un bene.
   * Tutto nasce dal fatto della settimana: annullato quello si annulla tutto, e la settimana non si rifà.
   */
  settimana(adesso: number): { settimana: number; bilanci: number; arruolati: number; disertori: number; comprati: number; venduti: number } | null {
    const v = this.politica.regoleDi('')
    if (v.acceso === false || v['patrimoni.acceso'] === false) return null
    const giorni = Math.max(1, Math.round(this.regola('giorni', 7)))
    const n = Math.floor(adesso / (giorni * GIORNO))
    const giro = this.giroDi(n, adesso)
    if (!giro) return null
    // a rotazione (di base): ogni fazione fa il bilancio nel suo giorno della settimana, dal seme
    const oggi = Math.floor(adesso / GIORNO) - n * giorni
    // una volta al giorno basta: chi diventa attivo a metà giornata muove dal giorno dopo
    if (oggi === giro.giorno && !giro.nuovo) return null
    giro.giorno = oggi
    const rotazione = v['patrimoni.rotazione'] !== false
    const vivo = (p: string) => this.o.governi?.vivo(p) ?? true
    const tocca = this.politica.fazioni().filter((fz) => { const c = this.politica.capo(fz.codice); return c && vivo(c.persona) && !giro.fatte.has(fz.codice) && (!rotazione || figlio(this.seme, `turno/${fz.codice}`) % giorni <= oggi) })
    if (!tocca.length && !giro.nuovo) return null
    giro.nuovo = false
    const K = giro.K
    const out = { settimana: n, bilanci: 0, arruolati: 0, disertori: 0, comprati: 0, venduti: 0 }
    const riserva = this.regola('riserva', 4)
    for (const fz of tocca) {
      giro.fatte.add(fz.codice)
      const { entrate, spese } = this.entrate(fz.codice, adesso)
      const soldati = this.soldati(fz.codice)
      const mant = this.mantenimento(fz.codice, soldati)
      const netto = entrate - spese - mant
      const dopo = this.oro(fz.codice) + netto
      this.giornale.scrivi({ genere: BILANCIO, chi: [fz.codice], quando: adesso, segreto: true, origine: 'motore', da: this.firma,
        dati: { entrate, spese, mantenimento: mant, oro: netto, dopo, soldati, per: K } })
      out.bilanci++
      const d = dado(figlio(this.seme, `bilancio/${n}/${fz.codice}`))
      if (dopo < 0) {
        if (soldati > 0) {
          const via = Math.max(1, Math.ceil(soldati * this.regola('diserzione', 0.2)))
          this.arruola(fz.codice, -via, adesso, { origine: 'motore', motivo: 'diserzione', per: K })
          out.disertori += via
        } else {
          const b = this.beni(fz.codice).sort((x, y) => x.resa - y.resa)[0]
          if (b) { this.cedi(b.codice, adesso, { origine: 'motore', per: K }); out.venduti++ }
        }
        continue
      }
      const mie = new Set(this.o.attitudini?.(fz.codice) ?? [])
      const marziale = ['marziale', 'spietata', 'ambiziosa'].some((a) => mie.has(a))
      const libero = entrate - spese
      if (marziale) {
        // arruola fino a una parte degli abitanti per settimana, finché il mantenimento sta nelle entrate e resta la riserva
        const costo = this.regola('reclutamento', 5)
        let r = Math.min(Math.floor(this.abitantiDi(fz.codice) * this.regola('recluta', 0.01)), Math.floor((dopo - riserva * mant) / costo))
        while (r > 0 && this.mantenimento(fz.codice, soldati + r) > libero) r--
        if (r > 0) { this.arruola(fz.codice, r, adesso, { origine: 'motore', pagato: true, per: K }); out.arruolati += r; continue }
      }
      const fondo = dopo - riserva * (spese + mant)
      if (fondo > 0 && (!marziale || d.numero() < 0.5)) {
        const t = this.sceglibene(fz.codice, d, fondo)
        if (t) { this.acquista(fz.codice, t.tipo.id, t.area, adesso, { origine: 'motore', per: K }); out.comprati++ }
      }
    }
    return out
  }

  /** La settimana n: il suo fatto e le fazioni che hanno già fatto il bilancio (dopo un riavvio, dal giornale). */
  private giro: { n: number; K: string; fatte: Set<string>; nuovo: boolean; giorno: number; chiuso: boolean } | null = null
  private giroDi(n: number, adesso: number): { n: number; K: string; fatte: Set<string>; nuovo: boolean; giorno: number; chiuso: boolean } | null {
    if (this.giro?.n === n) return this.giro.chiuso ? null : this.giro
    if (n < this.ultima) return null
    if (n === this.ultima) {
      const k = this.giornale.leggi({ generi: [SETTIMANA], annullati: true, limite: 5 }).find((f) => num(f.dati.settimana, -1) === n)
      if (!k || k.annullato) return null
      const fatte = new Set(this.giornale.leggi({ generi: [BILANCIO], annullati: true, dal: k.quando, limite: 10_000 }).filter((f) => f.dati.per === k.codice).map((f) => f.chi[0]))
      return (this.giro = { n, K: k.codice, fatte, nuovo: false, giorno: -1, chiuso: false })
    }
    const K = this.giornale.scrivi({ genere: SETTIMANA, chi: [this.firma], quando: adesso, origine: 'motore', da: this.firma, dati: { settimana: n } }).codice
    return (this.giro = { n, K, fatte: new Set(), nuovo: true, giorno: -1, chiuso: false })
  }

  // ---------- giornale ----------

  private nasce(causa: string, figlio_: string): void { (this.nati.get(causa) ?? this.nati.set(causa, []).get(causa)!).push(figlio_) }
  private lista(fz: string): Fatto[] { return this.movimenti.get(fz) ?? this.movimenti.set(fz, []).get(fz)! }

  private tieni(f: Fatto): void {
    if (f.annullato) return
    if (f.da === this.firma && typeof f.dati.per === 'string') this.nasce(f.dati.per, f.codice)
    if (f.genere === TESORO || f.genere === ESERCITO || f.genere === BILANCIO || f.genere === RISORSA) { this.lista(f.chi[0]).push(f); this.memo.delete(f.chi[0]) }
    else if (f.genere === BENE) this.posseduti.set(f.codice, f)
    else if (f.genere === CEDUTO) this.ceduti.set(String(f.dati.bene), f.codice)
    else if (f.genere === SETTIMANA) this.ultima = Math.max(this.ultima, num(f.dati.settimana, -1))
  }

  private togli(f: Fatto): void {
    if (f.genere === TESORO || f.genere === ESERCITO || f.genere === BILANCIO || f.genere === RISORSA) {
      const l = this.movimenti.get(f.chi[0])
      if (l) this.movimenti.set(f.chi[0], l.filter((x) => x.codice !== f.codice))
      this.memo.delete(f.chi[0])
    } else if (f.genere === BENE) this.posseduti.delete(f.codice)
    else if (f.genere === CEDUTO) this.ceduti.delete(String(f.dati.bene))
    // una settimana annullata non si rifà: l'ultima resta quella
  }

  private alFatto(f: Fatto, cosa: 'scritto' | 'annullato'): void {
    if (cosa === 'annullato') {
      if (this.giro && f.codice === this.giro.K) this.giro.chiuso = true
      if (PROPRI.includes(f.genere) || f.genere === RISORSA) this.togli(f)
      const figli = this.nati.get(f.codice) ?? []
      this.nati.delete(f.codice)
      for (const c of [...figli].reverse()) if (!this.giornale.fatto(c)?.annullato) this.giornale.annulla(c, `annullato ${f.codice}`)
      return
    }
    if (PROPRI.includes(f.genere) || f.genere === RISORSA) this.tieni(f)
    // l'influenza cambia gli abitanti tenuti: il conto dei soldati di partenza resta fisso, il mantenimento si rilegge
  }
}

/** Da un valore 0-100 della curva al numero: x = −scala × ln(1 − v/100). */
function inverso(v: number, scala: number): number { return -scala * Math.log(1 - Math.max(0, Math.min(99, v)) / 100) }
