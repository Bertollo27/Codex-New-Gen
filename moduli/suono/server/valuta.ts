// LE SEZIONI DA VALUTARE (Nico 17/12/2026: «seleziono il mood e lui suona, con un pulsante inizio la sezione di
// valutazione, poi mi sposto e faccio altro, pulsante stop alla sezione, voto e nota di motivazione»; serve ad
// addestrare il gusto del compositore). Il back tiene il diario di ogni battuta scritta (numerata) e di ogni richiesta
// del master; la pagina dice solo quale battuta si sente quando preme Inizia e Stop. Al voto, la sezione si salva
// intera in <dati>/suono/gusto/valutazioni/<id>.json nel formato «suono.gusto.valutazione/1», che il gusto legge.
import { existsSync, mkdirSync, readdirSync, readFileSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { LIBRERIA_BRANI, type Battuta, type NotaScritta } from '../cantieri/compositore/improvvisatore/improvvisatore.ts'
import { partitura } from './partitura.ts'
import { Errore, type Contesto } from './catalogo.ts'

export const FORMATO = 'suono.gusto.valutazione/1'
/** Quante battute scritte tiene il diario (circa un'ora e mezza di musica). */
const DIARIO_MAX = 3000

/** Una battuta come la registra il diario: cosa c'era scritto e in che situazione (mood, tensione, fase della regia). */
export interface BattutaDiario extends Battuta { n: number; quando: string; metro: string; mood: string; tensione: number; fase: string; chiesto: string | null }
/** Una correzione del master su una nota (nel riascolto): altezza nuova o nota tolta. La nota originale resta nel file. */
export interface Correzione { n: number; i: number; midi: number | null }
/** Un commento a qualunque livello: tutta la sezione, alcune battute, uno strumento, una nota sola. */
export interface Commento { id: number; da: number | null; a: number | null; strumento: string | null; nota: number | null; voto: number | null; testo: string; quando: string }
/** Una richiesta del master (mood, tensione, modo), con la battuta che era appena stata scritta. */
export interface Richiesta { quando: string; dopo: number; mood: string; tensione: number | null; modo: string }
interface Aperta { id: string; inizio: string; da: number; mood: string; tensione: number }
interface Chiusa extends Aperta { fine: string; a: number; correzioni: Correzione[]; commenti: Commento[] }

/** Il file salvato di una sezione votata: è il pasto del gusto del compositore. */
export interface Valutazione {
  formato: typeof FORMATO
  id: string; inizio: string; fine: string; secondi: number
  voto: number; nota: string
  /** in sintesi: cosa si è sentito */
  riassunto: { battute: number; mood: string[]; brani: string[]; sezioni: string[]; tensione: { min: number; media: number; max: number }; strumenti: string[]; note: number }
  /** le richieste del master durante la sezione (cambi di mood, tensione, modo) */
  richieste: Richiesta[]
  /** ogni battuta sentita, con le note esatte (originali) e il perché delle scelte */
  battute: BattutaDiario[]
  /** le note corrette dal master nel riascolto (n = battuta, i = posto della nota nella battuta) */
  correzioni: Correzione[]
  /** i commenti dal generale al particolare, ognuno col suo voto facoltativo */
  commenti: Commento[]
}
export type VoceValutazione = Omit<Valutazione, 'battute' | 'richieste' | 'formato' | 'correzioni' | 'commenti'> & { richieste: number; correzioni: number; commenti: number }

let diario: BattutaDiario[] = []
let richieste: Richiesta[] = []
let contatore = 0
let aperta: Aperta | null = null
let chiusa: Chiusa | null = null

const ora = () => new Date().toISOString()
const cartella = (ctx: Contesto) => join(ctx.dati, 'suono', 'gusto', 'valutazioni')

/** Il back scrive una battuta: le dà un numero e la mette nel diario. */
export function annota(b: Battuta, s: { mood: string; tensione: number; fase: string; chiesto: string | null }): BattutaDiario {
  const x: BattutaDiario = { ...b, n: ++contatore, quando: ora(), metro: LIBRERIA_BRANI.find((y) => y.id === b.brano)?.metro ?? '4/4', mood: s.mood, tensione: Math.round(s.tensione), fase: s.fase, chiesto: s.chiesto }
  diario.push(x)
  // il diario non scorda le battute di una sezione ancora da votare
  const tieni = Math.min(aperta?.da ?? Infinity, chiusa?.da ?? Infinity)
  if (diario.length > DIARIO_MAX) diario = diario.filter((y, i) => i >= diario.length - DIARIO_MAX || y.n >= tieni)
  return x
}
export function annotaRichiesta(r: Omit<Richiesta, 'quando' | 'dopo'>) {
  richieste.push({ ...r, quando: ora(), dopo: contatore })
  if (richieste.length > 500) richieste = richieste.slice(-500)
}
/** Ricomincia da capo: il diario resta (la sezione aperta può attraversare un riavvio della musica). */
export function numeroUltima() { return contatore }

const numero = (x: unknown, nome: string) => {
  const v = Number(x); if (!Number.isFinite(v)) throw new Errore(`Manca ${nome}`); return Math.round(v)
}
const ultimoMood = () => diario.at(-1) ?? null

export function stato() {
  return { aperta: aperta ? { inizio: aperta.inizio, da: aperta.da } : null, chiusa: chiusa ? { inizio: chiusa.inizio, fine: chiusa.fine, da: chiusa.da, a: chiusa.a, battute: battuteTra(chiusa.da, chiusa.a).length } : null }
}

/** Inizia una sezione dalla battuta che il master sta ascoltando (se la pagina non lo sa, dall'ultima scritta). */
export function inizia(x: Record<string, unknown>) {
  if (aperta) throw new Errore('Una sezione è già aperta: premi Stop prima di iniziarne un\'altra')
  const da = x.battuta === undefined || x.battuta === null ? contatore : numero(x.battuta, 'la battuta')
  const u = ultimoMood()
  aperta = { id: new Date().toISOString().replace(/[:.]/g, '-'), inizio: ora(), da: Math.max(1, da), mood: u?.mood ?? '', tensione: u?.tensione ?? 0 }
  chiusa = null
  return stato()
}
/** Chiude la sezione sulla battuta che si sente adesso; poi aspetta il voto. */
export function ferma(x: Record<string, unknown>) {
  if (!aperta) throw new Errore('Nessuna sezione aperta')
  const a = x.battuta === undefined || x.battuta === null ? contatore : numero(x.battuta, 'la battuta')
  chiusa = { ...aperta, fine: ora(), a: Math.max(aperta.da, a), correzioni: [], commenti: [] }
  aperta = null
  return stato()
}
/** Butta via la sezione aperta o in attesa del voto. */
export function scarta() { aperta = null; chiusa = null; return stato() }

const battuteTra = (da: number, a: number) => diario.filter((b) => b.n >= da && b.n <= a)

const daChiudere = () => { if (!chiusa) throw new Errore(aperta ? 'Premi Stop per chiudere la sezione' : 'Nessuna sezione chiusa'); return chiusa }

/** Le battute con le correzioni del master applicate (per il riascolto e la partitura). Ogni nota porta il suo posto
 *  originale (i) e se è corretta; le note tolte restano segnate (tolta) per poterle rimettere. */
export function corrette(battute: BattutaDiario[], cor: Correzione[]) {
  const per = new Map(cor.map((c) => [`${c.n}|${c.i}`, c]))
  return battute.map((b) => ({ ...b, note: b.note.map((x, i) => {
    const c = per.get(`${b.n}|${i}`)
    return { ...x, i, originale: x.midi, midi: c && c.midi !== null ? c.midi : x.midi, corretta: !!c, tolta: !!c && c.midi === null }
  }) }))
}
export type NotaVista = NotaScritta & { i: number; originale: number; corretta: boolean; tolta: boolean }

/** La sezione chiusa come la vede la card del voto: battute corrette, commenti e la partitura MusicXML. */
export function sezione() {
  const c = daChiudere(), b = corrette(battuteTra(c.da, c.a), c.correzioni)
  return { inizio: c.inizio, fine: c.fine, da: c.da, a: c.a, battute: b, commenti: c.commenti, correzioni: c.correzioni.length,
    strumenti: [...new Set(b.flatMap((x) => x.note.map((n) => n.strumento)))].sort(), partitura: partitura(b, `Sezione delle ${new Date(c.inizio).toLocaleTimeString('it-IT', { hour: '2-digit', minute: '2-digit' })}`) }
}
/** Corregge una nota: midi nuovo (altezza), null (la toglie) o «ripristina» (torna com'era). */
export function correggi(x: Record<string, unknown>) {
  const c = daChiudere(), n = numero(x.battuta, 'la battuta'), i = numero(x.nota, 'la nota')
  const b = battuteTra(c.da, c.a).find((y) => y.n === n); if (!b || !b.note[i]) throw new Errore('Nota non trovata nella sezione')
  c.correzioni = c.correzioni.filter((y) => !(y.n === n && y.i === i))
  if (!x.ripristina) {
    const midi = x.midi === null ? null : Math.max(0, Math.min(127, numero(x.midi, "l'altezza")))
    if (midi !== b.note[i].midi) c.correzioni.push({ n, i, midi })
  }
  return sezione()
}
/** Un commento a qualunque livello. Senza battute, strumento e nota vale per tutta la sezione. */
export function commenta(x: Record<string, unknown>) {
  const c = daChiudere(), testo = String(x.testo ?? '').trim().slice(0, 4000)
  const opz = (k: string) => (x[k] === undefined || x[k] === null || x[k] === '' ? null : numero(x[k], k))
  const voto = opz('voto'); if (voto !== null && (voto < 1 || voto > 10)) throw new Errore('Il voto va da 1 a 10')
  if (!testo && voto === null) throw new Errore('Scrivi una nota o dai un voto')
  let da = opz('da'), a = opz('a'); if (da !== null && a === null) a = da; if (da !== null && a !== null && a < da) [da, a] = [a, da]
  const strumento = x.strumento ? String(x.strumento) : null, nota = opz('nota')
  if (nota !== null && (da === null || da !== a)) throw new Errore('Una nota sola va indicata con la sua battuta')
  c.commenti.push({ id: (c.commenti.at(-1)?.id ?? 0) + 1, da, a, strumento, nota, voto, testo, quando: ora() })
  return sezione()
}
export function togliCommento(x: Record<string, unknown>) {
  const c = daChiudere(), id = numero(x.id, 'il commento'); c.commenti = c.commenti.filter((y) => y.id !== id); return sezione()
}

/** Il voto (1-10) e la nota: salva la sezione intera, così com'è stata suonata. */
export function vota(ctx: Contesto, x: Record<string, unknown>): VoceValutazione {
  if (!chiusa) throw new Errore(aperta ? 'Premi Stop per chiudere la sezione prima di votarla' : 'Nessuna sezione da votare')
  const voto = numero(x.voto, 'il voto')
  if (voto < 1 || voto > 10) throw new Errore('Il voto va da 1 a 10')
  const nota = String(x.nota ?? '').trim().slice(0, 4000)
  const battute = battuteTra(chiusa.da, chiusa.a)
  if (!battute.length) throw new Errore('La sezione non ha battute suonate: fai partire la musica e riprova')
  const c = chiusa
  const tens = battute.map((b) => b.tensione)
  const v: Valutazione = {
    formato: FORMATO, id: c.id, inizio: c.inizio, fine: c.fine,
    secondi: Math.round(battute.reduce((s, b) => s + b.durata, 0) * 10) / 10,
    voto, nota,
    riassunto: {
      battute: battute.length,
      mood: [...new Set(battute.map((b) => b.mood))], brani: [...new Set(battute.map((b) => b.brano))],
      sezioni: [...new Set(battute.map((b) => `${b.brano} ${b.sezione}`))],
      tensione: { min: Math.min(...tens), media: Math.round(tens.reduce((s, t) => s + t, 0) / tens.length), max: Math.max(...tens) },
      strumenti: [...new Set(battute.flatMap((b) => b.note.map((n) => n.strumento)))].sort(),
      note: battute.reduce((s, b) => s + b.note.length, 0),
    },
    richieste: richieste.filter((r) => r.dopo >= c.da - 1 && r.dopo <= c.a),
    battute, correzioni: c.correzioni, commenti: c.commenti,
  }
  mkdirSync(cartella(ctx), { recursive: true })
  writeFileSync(join(cartella(ctx), `${v.id}.json`), JSON.stringify(v))
  chiusa = null
  return voce(v)
}

const voce = (v: Valutazione): VoceValutazione => ({ id: v.id, inizio: v.inizio, fine: v.fine, secondi: v.secondi, voto: v.voto, nota: v.nota, riassunto: v.riassunto, richieste: v.richieste.length, correzioni: v.correzioni?.length ?? 0, commenti: v.commenti?.length ?? 0 })

/** Le sezioni votate, dalla più recente (senza le note suonate: per quelle si apre il file). */
export function elenco(ctx: Contesto, x: Record<string, unknown> = {}): VoceValutazione[] {
  const dir = cartella(ctx)
  if (!existsSync(dir)) return []
  const quante = Math.max(1, Math.min(500, Number(x.quante ?? 50)))
  return readdirSync(dir).filter((f) => f.endsWith('.json')).sort().reverse().slice(0, quante).flatMap((f) => {
    try { const v = JSON.parse(readFileSync(join(dir, f), 'utf8')) as Valutazione; return v.formato === FORMATO ? [voce(v)] : [] } catch { return [] }
  })
}

/** Solo per le prove: rimette tutto a zero. */
export function _azzera() { diario = []; richieste = []; contatore = 0; aperta = null; chiusa = null }
