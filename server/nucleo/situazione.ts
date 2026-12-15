// La SCHEDA DELLE VARIABILI (regole V3-V4, specs/006-scheda-variabili; sostanza da condiviso/situazione.ts del Codex di
// prima). Un vocabolario unico di ASSI e PAROLE per tutta la campagna (le stesse parole per motori, librerie e tag) e per
// ogni entità la sua SITUAZIONE: per asse la parola che vale. Si eredita dall'alto lungo la matrioska delle entità
// (mondo › regione › città › stanza › PNG e oggetti che ci stanno). Ordine: forzatura veloce del tavolo (la più vicina)
// → parola scritta (la più vicina) → base dell'asse. Ogni valore dice da dove viene.
// Gli assi con «fonte: tempo» (stagione, ora) non si scrivono a mano: li darà il motore del tempo, per ogni gruppo.
// Letture da una memoria per campagna, rifatta solo quando cambia qualcosa. Cambi nel registro del nucleo, con Annulla.

import type { DatabaseSync } from 'node:sqlite'
import { Errore } from '../azioni/catalogo.ts'
import { nuovoCodice } from './codici.ts'
import * as anagrafe from './anagrafe.ts'
import { cambia, registraTabella, riferimentoAttuale, scadenze, type Riga } from './motori.ts'
import type { Asse, OrigineSituazione, SituazioneRisolta } from '../../condiviso/tipi.ts'

const CHI = 'situazione'

interface Memoria {
  assi: Asse[]
  scritte: Map<string, Map<string, { parola: string; intensita: number | null }>>
  forzature: { codice: string; entita: string; asse: string; parola: string; intensita: number | null; fine: string; rif: string; creato: string }[]
}
const MEMORIE = new WeakMap<DatabaseSync, Memoria>()
const dimentica = (db: DatabaseSync) => { MEMORIE.delete(db) }
registraTabella('mondo_assi', ['nome'], dimentica)
registraTabella('mondo_situazione', ['entita', 'asse'], dimentica)
registraTabella('gioco_forzature', ['codice'], dimentica)

function memoria(db: DatabaseSync): Memoria {
  let m = MEMORIE.get(db)
  if (m) return m
  const assi = (db.prepare('SELECT nome, parole, madri, base, fonte FROM mondo_assi ORDER BY ordine, nome').all() as { nome: string; parole: string; madri: string; base: string | null; fonte: string | null }[])
    .map((r) => ({ nome: r.nome, parole: JSON.parse(r.parole) as string[], madri: JSON.parse(r.madri) as Record<string, string>, base: r.base, fonte: r.fonte === 'tempo' ? 'tempo' as const : null }))
  const scritte = new Map<string, Map<string, { parola: string; intensita: number | null }>>()
  for (const r of db.prepare('SELECT entita, asse, parola, intensita FROM mondo_situazione').all() as { entita: string; asse: string; parola: string; intensita: number | null }[]) {
    if (!scritte.has(r.entita)) scritte.set(r.entita, new Map())
    scritte.get(r.entita)!.set(r.asse, { parola: r.parola, intensita: r.intensita })
  }
  const forzature = db.prepare('SELECT codice, entita, asse, parola, intensita, fine, rif, creato FROM gioco_forzature WHERE tolto = 0 ORDER BY creato DESC').all() as Memoria['forzature']
  m = { assi, scritte, forzature }
  MEMORIE.set(db, m)
  return m
}

const norma = (x: unknown) => String(x ?? '').trim().toLowerCase()
function asseDi(m: Memoria, nome: unknown): Asse {
  const a = m.assi.find((x) => x.nome === norma(nome))
  if (!a) throw new Errore(`Asse sconosciuto: ${String(nome)} (ci sono: ${m.assi.map((x) => x.nome).join(', ')})`)
  return a
}
function parolaDi(a: Asse, x: unknown): string {
  const p = norma(x)
  if (!a.parole.includes(p)) throw new Errore(`«${String(x)}» non è una parola dell'asse ${a.nome} (${a.parole.join(', ')})`)
  return p
}
function intensitaDi(x: unknown): number | null {
  if (x === undefined || x === null || x === '') return null
  const n = Number(x)
  if (!Number.isFinite(n) || n < 0 || n > 100) throw new Errore('L\'intensità va da 0 a 100')
  return Math.round(n)
}
const scrivibile = (a: Asse) => { if (a.fonte) throw new Errore(`L'asse ${a.nome} lo dà il motore del tempo: non si scrive a mano`); return a }

// ---------- vocabolario ----------
export const assi = (db: DatabaseSync): Asse[] => memoria(db).assi

/** Crea o cambia un asse: parole, madri (figlia → madre), base. Non toglie parole che qualcuno usa. */
export function scriviAsse(db: DatabaseSync, d: { nome?: unknown; parole?: unknown; madri?: unknown; base?: unknown }): Asse[] {
  const m = memoria(db)
  const nome = norma(d.nome)
  if (!/^[a-zà-ù][a-zà-ù ]{0,29}$/.test(nome)) throw new Errore('Il nome dell\'asse va da 1 a 30 lettere')
  const parole = [...new Set((Array.isArray(d.parole) ? d.parole : []).map(norma).filter(Boolean))]
  if (!parole.length) throw new Errore('Un asse vuole almeno una parola')
  const madri = Object.fromEntries(Object.entries(d.madri && typeof d.madri === 'object' ? d.madri as Record<string, unknown> : {}).map(([f, x]) => [norma(f), norma(x)]))
  for (const [f, x] of Object.entries(madri)) if (!parole.includes(f) || !parole.includes(x) || f === x) throw new Errore(`Madre non valida: ${f} → ${x}`)
  for (const f of Object.keys(madri)) { const visti = new Set([f]); let x = madri[f]; while (x) { if (visti.has(x)) throw new Errore(`Le madri fanno un giro: ${f}`); visti.add(x); x = madri[x] } }
  const base = d.base === undefined || d.base === null || d.base === '' ? null : norma(d.base)
  if (base && !parole.includes(base)) throw new Errore(`La base «${base}» non è fra le parole`)
  const gia = m.assi.find((a) => a.nome === nome)
  if (gia) {
    const usate = new Set([...[...m.scritte.values()].flatMap((s) => s.get(nome)?.parola ?? []), ...m.forzature.filter((f) => f.asse === nome).map((f) => f.parola)])
    const via = [...usate].filter((p) => !parole.includes(p))
    if (via.length) throw new Errore(`Queste parole sono usate e non si possono togliere: ${via.join(', ')}`)
  }
  const ordine = gia ? m.assi.indexOf(gia) + 1 : m.assi.length + 1
  cambia(db, CHI, null, `${gia ? 'Cambiato' : 'Nuovo'} l'asse ${nome}`, [{ tabella: 'mondo_assi', chiave: [nome], dopo: { nome, parole: JSON.stringify(parole), madri: JSON.stringify(madri), base, fonte: gia?.fonte ?? null, ordine } }])
  return assi(db)
}

/** Toglie un asse che nessuno usa (gli assi del tempo restano). */
export function togliAsse(db: DatabaseSync, nome: unknown): Asse[] {
  const m = memoria(db)
  const a = asseDi(m, nome)
  if (a.fonte) throw new Errore(`L'asse ${a.nome} serve al motore del tempo`)
  if ([...m.scritte.values()].some((s) => s.has(a.nome)) || m.forzature.some((f) => f.asse === a.nome)) throw new Errore(`L'asse ${a.nome} è usato: togli prima le situazioni che lo scrivono`)
  cambia(db, CHI, null, `Tolto l'asse ${a.nome}`, [{ tabella: 'mondo_assi', chiave: [a.nome], dopo: null }])
  return assi(db)
}

// ---------- situazione ----------
// Stagione e ora le dà il motore del tempo (per un PG o per il mondo): si iscrive qui, così la scheda non lo conosce.
let fonteTempo: ((db: DatabaseSync, per: string | null) => Record<string, string>) | null = null
export function registraFonteTempo(fn: (db: DatabaseSync, per: string | null) => Record<string, string>) {
  if (fonteTempo) throw new Error('Fonte del tempo già iscritta')
  fonteTempo = fn
}
const valida = (db: DatabaseSync, f: Memoria['forzature'][number]) => riferimentoAttuale(db, f.fine) === f.rif

/** La situazione risolta di un'entità: per ogni asse parola, intensità e origine. Stagione e ora valgono per il PG «per»
 *  (o per l'entità stessa se è un PG, o per il mondo). */
export function leggi(db: DatabaseSync, codice: unknown, per?: unknown): SituazioneRisolta {
  const e = anagrafe.leggi(db, codice)
  const chi = per ? anagrafe.leggi(db, per).codice : e.tipo === 'pg' ? e.codice : null
  const dalTempo = fonteTempo ? fonteTempo(db, chi) : {}
  const m = memoria(db)
  const idx = anagrafe.indice(db)
  const catena: string[] = []
  for (let c: string | null = e.codice; c; c = idx.perCodice.get(c)?.dentro ?? null) catena.push(c)
  const attive = m.forzature.filter((f) => valida(db, f))
  const out: SituazioneRisolta = {}
  for (const a of m.assi) {
    let trovato: { parola: string; intensita: number | null; origine: OrigineSituazione } | null = null
    for (const c of catena) {
      const f = attive.find((x) => x.entita === c && x.asse === a.nome)
      if (f) { trovato = { parola: f.parola, intensita: f.intensita, origine: { da: 'tavolo', entita: c, forzatura: f.codice } }; break }
    }
    if (!trovato) for (const c of catena) {
      const s = m.scritte.get(c)?.get(a.nome)
      if (s) { trovato = { ...s, origine: c === e.codice ? { da: 'qui' } : { da: 'contenitore', entita: c } }; break }
    }
    if (!trovato && a.fonte && a.parole.includes(dalTempo[a.nome])) trovato = { parola: dalTempo[a.nome], intensita: null, origine: { da: 'tempo' } }
    if (!trovato && a.base) trovato = { parola: a.base, intensita: null, origine: { da: 'base' } }
    if (trovato) out[a.nome] = trovato
  }
  return out
}

/** Scrive (o toglie, con parola vuota) la parola di un asse su un'entità: vale anche per quello che contiene. */
export function scrivi(db: DatabaseSync, d: { entita?: unknown; asse?: unknown; parola?: unknown; intensita?: unknown }): SituazioneRisolta {
  const e = anagrafe.leggi(db, d.entita)
  const a = scrivibile(asseDi(memoria(db), d.asse))
  const togli = d.parola === null || d.parola === undefined || d.parola === ''
  const dopo: Riga | null = togli ? null : { entita: e.codice, asse: a.nome, parola: parolaDi(a, d.parola), intensita: intensitaDi(d.intensita) }
  cambia(db, CHI, e.codice, togli ? `${a.nome} di ${e.nome} torna ereditato` : `${a.nome} di ${e.nome}: ${dopo!.parola}`, [{ tabella: 'mondo_situazione', chiave: [e.codice, a.nome], dopo }])
  return leggi(db, e.codice)
}

/** Forzatura veloce al tavolo: vale (anche per il contenuto) finché la sua scadenza non cambia, poi torna l'ereditato. */
export function forza(db: DatabaseSync, d: { entita?: unknown; asse?: unknown; parola?: unknown; intensita?: unknown; fine?: unknown; motivo?: unknown }): SituazioneRisolta {
  const e = anagrafe.leggi(db, d.entita)
  const a = scrivibile(asseDi(memoria(db), d.asse))
  const fine = norma(d.fine) || 'mano'
  const rif = riferimentoAttuale(db, fine)
  if (rif === null) throw new Errore(`Scadenza non disponibile adesso: ${fine} (ci sono: ${scadenze().join(', ')})`)
  const codice = nuovoCodice('fz', (db.prepare('SELECT codice FROM gioco_forzature').all() as { codice: string }[]).map((r) => r.codice))
  const parola = parolaDi(a, d.parola)
  cambia(db, CHI, e.codice, `${a.nome} di ${e.nome}: ${parola} al tavolo fino a: ${fine}`, [{ tabella: 'gioco_forzature', chiave: [codice], dopo: {
    codice, entita: e.codice, asse: a.nome, parola, intensita: intensitaDi(d.intensita), fine, rif, motivo: String(d.motivo ?? '').trim().slice(0, 200), creato: new Date().toISOString(), tolto: 0,
  } }])
  return leggi(db, e.codice)
}

/** Toglie una forzatura prima della sua scadenza. */
export function togliForzatura(db: DatabaseSync, codice: unknown): SituazioneRisolta {
  const f = db.prepare('SELECT * FROM gioco_forzature WHERE codice = ? AND tolto = 0').get(String(codice ?? '')) as Riga | undefined
  if (!f) throw new Errore(`Forzatura sconosciuta: ${String(codice)}`)
  cambia(db, CHI, String(f.entita), `${f.asse} torna come prima`, [{ tabella: 'gioco_forzature', chiave: [String(f.codice)], dopo: { ...f, tolto: 1 } }])
  return leggi(db, f.entita)
}

/** Le forzature ancora valide. */
export const forzature = (db: DatabaseSync) => memoria(db).forzature.filter((f) => valida(db, f))
