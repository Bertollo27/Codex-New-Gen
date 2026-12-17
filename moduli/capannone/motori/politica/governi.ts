// I GOVERNI DEL MOTORE POLITICO (capannone, tappa 2; regole decise da Nico il 17/12/2026 in SCHEDA.md). Ogni area
// politica ha un governo: forma (fissa, cambia solo con un nodo di quest o la mano del master), successione, fazione che
// governa e cariche coi loro titolari. Alla morte di chi tiene una carica il motore calcola il successore: parte da solo,
// salvo la morte del reggente fuori dalla storia, che resta una proposta per la card del master. I PNG legati alla storia
// non muoiono: scompaiono per un mese, e chi «muore» troppo spesso si segnala. Tutto è un fatto sul giornale: annullata
// una morte, si annulla tutto ciò che ha causato (uscite, promozioni, successioni, proposte).

import type { Fatto, FattoNuovo, Origine } from '../../forme/fatti.ts'
import type { Carica, Governo, GovernoNuovo, OrigineForma, Proposta, Segnalazione, Successione, Titolare } from '../../forme/governi.ts'
import type { Giornale } from '../giornale/giornale.ts'
import { Politica, RANGHI } from './politica.ts'

export const GOVERNO = 'governo'
export const FORMA = 'forma-governo'
export const CARICA = 'carica'
export const MORTE = 'morte'
export const SCOMPARSA = 'scomparsa'
export const PROPOSTA = 'proposta'
export const ESITO = 'proposta-esito'
const GENERI = [GOVERNO, FORMA, CARICA, MORTE, SCOMPARSA, PROPOSTA, ESITO]
export const SUCCESSIONI: readonly Successione[] = ['ereditaria', 'elettiva', 'nomina', 'acclamazione']
const GIORNO = 1440
const num = (v: unknown, d: number) => (typeof v === 'number' && Number.isFinite(v) ? v : d)
const n = (c: string) => Number(c.slice(3))

/**
 * La forma di governo di un'area (Nico 17/12): dall'ambiente di lore se impostato, poi dalla campagna, altrimenti libera
 * (scelta del master o del seme).
 */
export function formaDi(o: { lore?: string | null; campagna?: string | null; libera: string }): { forma: string; origineForma: OrigineForma } {
  if (o.lore?.trim()) return { forma: o.lore.trim(), origineForma: 'lore' }
  if (o.campagna?.trim()) return { forma: o.campagna.trim(), origineForma: 'campagna' }
  if (!o.libera?.trim()) throw new Error('Una forma di governo ci vuole: dalla lore, dalla campagna o scelta libera')
  return { forma: o.libera.trim(), origineForma: 'libera' }
}

export interface OpzioniGoverni {
  /** Se un PNG è legato a quest o eventi (lo sa la Storia): allora non muore, scompare. Di base nessuno. */
  legatoAStoria?: (persona: string) => boolean
  /** I collegamenti di trama di una persona (nodi, eventi), da mostrare sulla card. Di base nessuno. */
  trama?: (persona: string) => string[]
  /** La stima di una persona verso un'altra (motore delle relazioni), per elezioni e nomine. Di base 0. */
  stima?: (da: string, verso: string, adesso: number) => number
  /** La linea di successione di una persona per i governi ereditari (le casate, tappa 3). Di base: la fazione per rango. */
  linea?: (persona: string) => string[]
  /** Chi prende il posto del capo morto in una fazione (le casate: il primo vivo della linea). Di base il più alto in rango. */
  erede?: (fazione: string, defunto: string, vivo: (p: string) => boolean) => string | null
  da?: string
}

export class Governi {
  readonly giornale: Giornale
  readonly politica: Politica
  private o: Required<Omit<OpzioniGoverni, 'linea' | 'erede' | 'da'>> & Pick<OpzioniGoverni, 'linea' | 'erede'>
  private firma: string
  /** area → fatti di governo e forma, in ordine */
  private storiaArea = new Map<string, Fatto[]>()
  /** area|carica → fatti carica, in ordine */
  private storiaCarica = new Map<string, Fatto[]>()
  private morti = new Map<string, Fatto>()
  private scomparse = new Map<string, Fatto[]>()
  private proposteAperte = new Map<string, Fatto>()
  /** fatto causa → fatti nati da lui (si annullano con lui) */
  private nati = new Map<string, string[]>()
  private smetti: () => void

  constructor(politica: Politica, o: OpzioniGoverni = {}) {
    this.politica = politica
    this.giornale = politica.giornale
    this.firma = o.da ?? 'politica-governi'
    this.o = { legatoAStoria: o.legatoAStoria ?? (() => false), trama: o.trama ?? (() => []), stima: o.stima ?? (() => 0), linea: o.linea, erede: o.erede }
    const tutti = this.giornale.leggi({ generi: GENERI, limite: 100_000 }).reverse()
    for (const f of tutti) this.tieni(f)
    // le cause valgono anche per uscite e legami scritti per una morte
    for (const f of this.giornale.leggi({ generi: ['fazione-uscita', 'legame'], limite: 100_000 })) if (typeof f.dati.per === 'string') this.nasce(f.dati.per, f.codice)
    this.smetti = this.giornale.ascolta(this.firma, '*', (f, cosa) => this.alFatto(f, cosa))
  }

  chiudi(): void { this.smetti() }

  // ---------- istituire e cambiare ----------

  /** Istituisce il governo di un'area, o cambia la fazione che governa (stessa forma: si può, Nico 17/12). */
  istituisci(g: GovernoNuovo, quando: number, origine: Origine = 'motore'): Governo {
    if (!this.politica.fazione(g.fazione)) throw new Error(`Fazione sconosciuta: ${g.fazione}`)
    if (!SUCCESSIONI.includes(g.successione)) throw new Error(`Successione sconosciuta: ${g.successione}`)
    if (!g.forma?.trim()) throw new Error('Un governo vuole la sua forma')
    const ora = this.governo(g.area)
    if (ora && (ora.forma !== g.forma || ora.successione !== g.successione)) throw new Error('La forma di governo è fissa: cambia solo con un nodo di quest o la mano del master (cambiaForma)')
    if (g.cariche.filter((c) => c.reggente).length !== 1) throw new Error('Un governo vuole una e una sola carica di reggente')
    const ids = new Set(g.cariche.map((c) => c.id))
    if (ids.size !== g.cariche.length) throw new Error('Due cariche con lo stesso id')
    for (const c of g.cariche) if (c.nominataDa && !ids.has(c.nominataDa)) throw new Error(`La carica ${c.id} è nominata da una carica che non c'è: ${c.nominataDa}`)
    this.giornale.scrivi({
      genere: GOVERNO, chi: [g.fazione], dove: g.area, quando, origine, da: this.firma,
      dati: { forma: g.forma, origineForma: g.origineForma, successione: g.successione, cariche: JSON.stringify(g.cariche) },
    })
    return this.governo(g.area)!
  }

  /** Cambia chi governa, dentro la stessa forma (mosse, esiti di quest, mano del master). */
  cambiaGovernante(area: string, fazione: string, quando: number, origine: Origine = 'motore'): Governo {
    const g = this.governo(area)
    if (!g) throw new Error(`Nessun governo nell'area ${area}`)
    return this.istituisci({ ...g, fazione }, quando, origine)
  }

  /** Cambia la forma di governo: solo con l'esito di un nodo di quest o con la mano del master (Nico 14/12 e 17/12). */
  cambiaForma(area: string, forma: string, successione: Successione, quando: number, o: { nodo?: string; origine?: Origine } = {}): Governo {
    const g = this.governo(area)
    if (!g) throw new Error(`Nessun governo nell'area ${area}`)
    if (!o.nodo && o.origine !== 'master') throw new Error('La forma di governo cambia solo con un nodo di quest o con la mano del master')
    if (!SUCCESSIONI.includes(successione)) throw new Error(`Successione sconosciuta: ${successione}`)
    const dati: Record<string, string> = { forma: forma.trim(), successione }
    if (o.nodo) dati.nodo = o.nodo
    this.giornale.scrivi({ genere: FORMA, chi: [g.fazione], dove: area, quando, origine: o.origine ?? 'motore', da: this.firma, dati })
    return this.governo(area)!
  }

  /** Mette una persona in una carica (a mano, per nomina, per successione). */
  nomina(area: string, carica: string, persona: string, quando: number, origine: Origine = 'motore', per?: string): Titolare {
    const g = this.governo(area)
    if (!g) throw new Error(`Nessun governo nell'area ${area}`)
    if (!g.cariche.some((c) => c.id === carica)) throw new Error(`Il governo di ${area} non ha la carica ${carica}`)
    if (this.morti.has(persona)) throw new Error(`${persona} è morto`)
    this.giornale.scrivi(this.fattoCarica(area, carica, persona, quando, origine, per))
    return this.titolare(area, carica)
  }

  // ---------- proposte (card del master) ----------

  proposte(): Proposta[] {
    return [...this.proposteAperte.values()].sort((a, b) => n(a.codice) - n(b.codice)).map((f) => ({
      codice: f.codice, tipo: 'successione', area: f.dove ?? '', carica: String(f.dati.carica), defunto: String(f.dati.defunto),
      ...this.successoreDi(f, f.quando),
      trama: String(f.dati.trama ?? '').split('|').filter(Boolean), quando: f.quando,
    }))
  }

  /** Il master conferma la proposta, anche con un altro successore (il master non è mai bloccato). */
  conferma(proposta: string, quando: number, successore?: string): Titolare {
    const f = this.proposteAperte.get(proposta)
    if (!f) throw new Error(`Proposta inesistente o già decisa: ${proposta}`)
    if (successore && !this.vivo(successore)) throw new Error(`${successore} è morto`)
    const chi = successore ?? this.successoreDi(f, quando).successore
    const esito = this.giornale.scrivi({ genere: ESITO, chi: [f.chi[0]], dove: f.dove ?? undefined, quando, origine: 'master', da: this.firma, dati: { proposta, esito: 'confermata', per: proposta } })
    const area = f.dove!, carica = String(f.dati.carica)
    this.giornale.scrivi(chi ? this.fattoCarica(area, carica, chi, quando, 'master', esito.codice) : this.fattoVacante(area, carica, quando, 'master', esito.codice))
    return this.titolare(area, carica)
  }

  /**
   * Il successore di una proposta: quello calcolato alla morte, o, se nel frattempo è morto anche lui, quello di adesso
   * (la card mostra sempre un vivo; il giro «tutto insieme» del 17/12 dava la carica a un morto).
   */
  private successoreDi(f: Fatto, adesso: number): { successore: string | null; perche: string } {
    const s = typeof f.dati.successore === 'string' ? f.dati.successore : null
    if (!s || this.vivo(s)) return { successore: s, perche: String(f.dati.perche ?? '') }
    const nuovo = this.successore(f.dove ?? '', String(f.dati.carica), String(f.dati.defunto), adesso)
    return { successore: nuovo.persona, perche: `${nuovo.perche} (il successore proposto, ${s}, è morto)` }
  }

  /** Il master scarta la proposta: la carica resta vacante finché non la assegna a mano. */
  scarta(proposta: string, quando: number): Titolare {
    const f = this.proposteAperte.get(proposta)
    if (!f) throw new Error(`Proposta inesistente o già decisa: ${proposta}`)
    const esito = this.giornale.scrivi({ genere: ESITO, chi: [f.chi[0]], dove: f.dove ?? undefined, quando, origine: 'master', da: this.firma, dati: { proposta, esito: 'scartata', per: proposta } })
    this.giornale.scrivi(this.fattoVacante(f.dove!, String(f.dati.carica), quando, 'master', esito.codice))
    return this.titolare(f.dove!, String(f.dati.carica))
  }

  // ---------- leggere ----------

  governo(area: string): Governo | null {
    let g = null as Governo | null
    for (const f of this.storiaArea.get(area) ?? []) {
      if (f.genere === GOVERNO) {
        g = { area, forma: String(f.dati.forma), origineForma: f.dati.origineForma as OrigineForma, successione: f.dati.successione as Successione, fazione: f.chi[0], cariche: JSON.parse(String(f.dati.cariche)) as Carica[], fatto: f.codice, dal: f.quando }
      } else if (g !== null) g = { ...(g as Governo), forma: String(f.dati.forma), successione: f.dati.successione as Successione, fatto: f.codice, dal: f.quando }
    }
    return g
  }
  aree(): string[] { return [...this.storiaArea.keys()].filter((a) => this.governo(a)).sort() }

  titolare(area: string, carica: string): Titolare {
    const f = (this.storiaCarica.get(`${area}|${carica}`) ?? []).at(-1)
    if (!f || f.dati.vacante === true) return { area, carica, persona: null, fatto: f?.codice ?? null, dal: f?.quando ?? 0 }
    return { area, carica, persona: f.chi[0], fatto: f.codice, dal: f.quando }
  }
  cariche(area: string): Titolare[] { return (this.governo(area)?.cariche ?? []).map((c) => this.titolare(area, c.id)) }
  /** Le cariche che tiene una persona. */
  caricheDi(persona: string): Titolare[] {
    return this.aree().flatMap((a) => this.cariche(a)).filter((t) => t.persona === persona)
  }

  vivo(persona: string): boolean { return !this.morti.has(persona) }
  /** Vivo e non scomparso in quel momento (i PNG legati alla storia tornano dopo un mese). */
  presente(persona: string, adesso: number): boolean {
    return this.vivo(persona) && !(this.scomparse.get(persona) ?? []).some((f) => f.quando <= adesso && num(f.dati.fino, 0) > adesso)
  }

  /** I PNG legati alla storia che «muoiono» troppo spesso (Nico 17/12): comportamento anomalo da guardare. */
  segnalazioni(adesso: number): Segnalazione[] {
    const v = this.politica.regoleDi('')
    const volte = Math.max(1, num(v['anomalia.volte'], 3)), giorni = num(v['anomalia.giorni'], 365)
    const out: Segnalazione[] = []
    for (const [persona, s] of this.scomparse) {
      const recenti = s.filter((f) => f.quando > adesso - giorni * GIORNO && f.quando <= adesso)
      if (recenti.length >= volte) out.push({ persona, volte: recenti.length, ultima: recenti.at(-1)!.quando })
    }
    return out.sort((a, b) => (a.persona < b.persona ? -1 : 1))
  }

  /** Il successore di una carica se si liberasse adesso, col perché (per la card e per la successione automatica). */
  successore(area: string, carica: string, uscente: string | null, adesso: number): { persona: string | null; perche: string } {
    const g = this.governo(area)
    if (!g) return { persona: null, perche: 'nessun governo' }
    const vivi = (v: string[]) => v.filter((p) => p !== uscente && this.vivo(p) && !p.startsWith('FZ-'))
    const membri = this.politica.membri(g.fazione).filter((m) => m.persona !== uscente && this.vivo(m.persona))
    const ordine = (ps: string[]) => {
      const pos = new Map(membri.map((m, i) => [m.persona, i]))
      return [...ps].sort((a, b) => (pos.get(a) ?? 1e9) - (pos.get(b) ?? 1e9) || (a < b ? -1 : 1))
    }
    const voto = (elettori: string[], candidati: string[]) => {
      if (!candidati.length) return null
      const voti = new Map<string, number>()
      for (const e of elettori) {
        const scelto = ordine(candidati.filter((c) => c !== e)).sort((a, b) => this.o.stima(e, b, adesso) - this.o.stima(e, a, adesso))[0] ?? e
        voti.set(scelto, (voti.get(scelto) ?? 0) + 1)
      }
      return ordine(candidati).sort((a, b) => (voti.get(b) ?? 0) - (voti.get(a) ?? 0))[0]
    }
    switch (g.successione) {
      case 'ereditaria': {
        const linea = uscente && this.o.linea ? vivi(this.o.linea(uscente)) : []
        if (linea.length) return { persona: linea[0], perche: 'primo vivo nella linea di successione' }
        const p = membri[0]?.persona ?? null
        return { persona: p, perche: p ? `nessuna linea di successione: il più alto in rango di ${g.fazione}` : 'nessun erede' }
      }
      case 'elettiva': {
        const collegio = membri.filter((m) => m.rango === 'capo' || m.rango === 'dignitario').map((m) => m.persona)
        const p = voto(collegio, collegio)
        return { persona: p, perche: p ? `eletto dal collegio (${collegio.length} elettori)` : 'collegio vuoto' }
      }
      case 'acclamazione': {
        const tutti = membri.map((m) => m.persona)
        const p = voto(tutti, membri.filter((m) => RANGHI.indexOf(m.rango) <= 2).map((m) => m.persona))
        return { persona: p, perche: p ? `acclamato dai ${tutti.length} membri` : 'nessuno da acclamare' }
      }
      case 'nomina': {
        const c = g.cariche.find((x) => x.id === carica)
        const da = c?.nominataDa ? this.titolare(area, c.nominataDa).persona : this.titolare(area, g.cariche.find((x) => x.reggente)!.id).persona
        const candidati = membri.map((m) => m.persona).filter((p) => p !== da)
        if (!da || da === uscente) {
          const p = membri[0]?.persona ?? null
          return { persona: p, perche: p ? 'manca chi nomina: il più alto in rango' : 'nessun candidato' }
        }
        const p = ordine(candidati).sort((a, b) => this.o.stima(da, b, adesso) - this.o.stima(da, a, adesso))[0] ?? null
        return { persona: p, perche: p ? `nominato da ${da}` : 'nessun candidato' }
      }
    }
  }

  // ---------- giornale ----------

  private fattoCarica(area: string, carica: string, persona: string, quando: number, origine: Origine, per?: string): FattoNuovo {
    const dati: Record<string, string> = { carica }
    if (per) dati.per = per
    return { genere: CARICA, chi: [persona], dove: area, quando, origine, da: this.firma, dati }
  }
  private fattoVacante(area: string, carica: string, quando: number, origine: Origine, per?: string): FattoNuovo {
    const dati: Record<string, string | boolean> = { carica, vacante: true }
    if (per) dati.per = per
    return { genere: CARICA, chi: [this.governo(area)!.fazione], dove: area, quando, origine, da: this.firma, dati }
  }

  private nasce(causa: string, figlio: string): void { (this.nati.get(causa) ?? this.nati.set(causa, []).get(causa)!).push(figlio) }

  private tieni(f: Fatto): void {
    if (typeof f.dati.per === 'string') this.nasce(f.dati.per, f.codice)
    if (f.genere === GOVERNO || f.genere === FORMA) (this.storiaArea.get(f.dove ?? '') ?? this.storiaArea.set(f.dove ?? '', []).get(f.dove ?? '')!).push(f)
    else if (f.genere === CARICA) { const k = `${f.dove}|${f.dati.carica}`; (this.storiaCarica.get(k) ?? this.storiaCarica.set(k, []).get(k)!).push(f) }
    else if (f.genere === MORTE) this.morti.set(f.chi[0], f)
    else if (f.genere === SCOMPARSA) (this.scomparse.get(f.chi[0]) ?? this.scomparse.set(f.chi[0], []).get(f.chi[0])!).push(f)
    else if (f.genere === PROPOSTA) this.proposteAperte.set(f.codice, f)
    else if (f.genere === ESITO) this.proposteAperte.delete(String(f.dati.proposta))
  }

  private togli(f: Fatto): void {
    const via = (m: Map<string, Fatto[]>, k: string) => m.set(k, (m.get(k) ?? []).filter((x) => x.codice !== f.codice))
    if (f.genere === GOVERNO || f.genere === FORMA) via(this.storiaArea, f.dove ?? '')
    else if (f.genere === CARICA) via(this.storiaCarica, `${f.dove}|${f.dati.carica}`)
    else if (f.genere === MORTE && this.morti.get(f.chi[0])?.codice === f.codice) this.morti.delete(f.chi[0])
    else if (f.genere === SCOMPARSA) via(this.scomparse, f.chi[0])
    else if (f.genere === PROPOSTA) this.proposteAperte.delete(f.codice)
    else if (f.genere === ESITO) {
      const p = this.giornale.fatto(String(f.dati.proposta))
      if (p && !p.annullato) this.proposteAperte.set(p.codice, p)
    }
  }

  private alFatto(f: Fatto, cosa: 'scritto' | 'annullato'): void {
    if (cosa === 'annullato') {
      if (GENERI.includes(f.genere)) this.togli(f)
      // annullata una causa, si annulla tutto quello che ha fatto nascere, dall'ultimo
      const figli = this.nati.get(f.codice) ?? []
      this.nati.delete(f.codice)
      for (const c of [...figli].reverse()) if (!this.giornale.fatto(c)?.annullato) this.giornale.annulla(c, `annullato ${f.codice}`)
      return
    }
    if (f.genere === 'fazione-uscita' || f.genere === 'legame') { if (typeof f.dati.per === 'string') this.nasce(f.dati.per, f.codice); return }
    if (!GENERI.includes(f.genere)) return
    if (f.genere === MORTE && this.morti.has(f.chi[0])) return // morto già: la seconda morte non fa niente
    this.tieni(f)
    if (f.genere === MORTE) this.allaMorte(f)
  }

  private allaMorte(f: Fatto): void {
    const p = f.chi[0], storia = f.dati.storia === true
    const v = this.politica.regoleDi('')
    // legato alla storia e morto fuori dalla storia: non muore, scompare per un mese (Nico 17/12)
    if (!storia && this.o.legatoAStoria(p)) {
      const giorni = Math.max(1, num(v['immortali.scompare'], 30))
      this.giornale.scrivi({ genere: SCOMPARSA, chi: [p], quando: f.quando, segreto: true, origine: 'motore', da: this.firma, dati: { fino: f.quando + giorni * GIORNO, morte: f.codice } })
      this.giornale.annulla(f.codice, `legato alla storia: scompare per ${giorni} giorni invece di morire`)
      return
    }
    const nuovi: FattoNuovo[] = []
    // esce dalle fazioni; se era capo, sale il più alto in rango (dentro la fazione è un cambio piccolo: parte da solo)
    const capoDi: string[] = []
    for (const m of this.politica.fazioniDi(p)) {
      nuovi.push(this.politica.fattoUscita(p, m.fazione, f.quando, { morte: true, per: f.codice }))
      if (m.rango === 'capo') capoDi.push(m.fazione)
    }
    // le cariche: il reggente fuori dalla storia chiede conferma, il resto parte da solo
    const proposte: FattoNuovo[] = []
    for (const t of this.caricheDi(p)) {
      const g = this.governo(t.area)!
      const reggente = g.cariche.find((c) => c.id === t.carica)?.reggente === true
      const s = this.successore(t.area, t.carica, p, f.quando)
      if (reggente && !storia && v['conferma.reggente'] !== false) {
        const dati: Record<string, string> = { tipo: 'successione', carica: t.carica, defunto: p, perche: s.perche, trama: this.o.trama(p).join('|'), per: f.codice }
        if (s.persona) dati.successore = s.persona
        proposte.push({ genere: PROPOSTA, chi: [g.fazione], dove: t.area, quando: f.quando, segreto: true, origine: 'motore', da: this.firma, dati })
      } else nuovi.push(s.persona ? this.fattoCarica(t.area, t.carica, s.persona, f.quando, 'motore', f.codice) : this.fattoVacante(t.area, t.carica, f.quando, 'motore', f.codice))
    }
    this.giornale.scriviTanti([...nuovi, ...proposte])
    for (const fz of capoDi) {
      const erede = this.o.erede?.(fz, p, (x) => x !== p && this.vivo(x)) ?? null
      const nuovo = erede ?? this.politica.membri(fz).find((m) => m.persona !== p && this.vivo(m.persona))?.persona
      if (nuovo) this.politica.entra(nuovo, fz, 'capo', f.quando, 'motore', f.codice)
    }
  }
}
