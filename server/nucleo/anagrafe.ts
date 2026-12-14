// L'ANAGRAFE DELLE ENTITÀ (regole V1, V6, V9, B6; specs/002-codici-indici-database): ogni entità del mondo ha un
// codice fisso tipo-àncora che non cambia quando la si rinomina o la si sposta. I motori la trovano da un INDICE
// in memoria (per codice, per contenitore, per tipo), riempito con una sola lettura all'apertura della campagna e
// aggiornato a ogni scrittura: le letture non toccano mai il database.

import type { DatabaseSync } from 'node:sqlite'
import { Errore } from '../azioni/catalogo.ts'
import { nuovoCodice, TIPI_ENTITA } from './codici.ts'
import type { Entita, TipoEntita } from '../../condiviso/tipi.ts'

interface Indice { perCodice: Map<string, Entita>; perDentro: Map<string | null, Set<string>>; perTipo: Map<TipoEntita, Set<string>> }

const INDICI = new WeakMap<DatabaseSync, Indice>()

function metti(i: Indice, e: Entita) {
  i.perCodice.set(e.codice, e)
  if (!i.perDentro.has(e.dentro)) i.perDentro.set(e.dentro, new Set())
  i.perDentro.get(e.dentro)!.add(e.codice)
  if (!i.perTipo.has(e.tipo)) i.perTipo.set(e.tipo, new Set())
  i.perTipo.get(e.tipo)!.add(e.codice)
}
function leva(i: Indice, e: Entita) {
  i.perCodice.delete(e.codice)
  i.perDentro.get(e.dentro)?.delete(e.codice)
  i.perTipo.get(e.tipo)?.delete(e.codice)
}

/** L'indice di una campagna: la prima volta si riempie con una sola lettura. */
export function indice(db: DatabaseSync): Indice {
  let i = INDICI.get(db)
  if (i) return i
  i = { perCodice: new Map(), perDentro: new Map(), perTipo: new Map() }
  for (const r of db.prepare('SELECT codice, tipo, nome, dentro, creata, cambiata FROM mondo_entita').all()) metti(i, { ...r } as unknown as Entita)
  INDICI.set(db, i)
  return i
}

const testo = (x: unknown, cosa: string) => {
  const s = typeof x === 'string' ? x.trim() : ''
  if (!s) throw new Errore(`${cosa} vuoto`)
  if (s.length > 200) throw new Errore(`${cosa} troppo lungo (al massimo 200 segni)`)
  return s
}

export function leggi(db: DatabaseSync, codice: unknown): Entita {
  const e = indice(db).perCodice.get(String(codice))
  if (!e) throw new Errore(`Entità sconosciuta: ${String(codice)}`)
  return e
}

/** Il contenitore indicato, controllato: deve esistere (null = in cima alla matrioska). */
function contenitore(db: DatabaseSync, dentro: unknown): string | null {
  if (dentro === undefined || dentro === null || dentro === '') return null
  return leggi(db, dentro).codice
}

export function crea(db: DatabaseSync, d: { tipo?: unknown; nome?: unknown; dentro?: unknown }): Entita {
  const tipo = d.tipo as TipoEntita
  if (!TIPI_ENTITA.includes(tipo)) throw new Errore(`Tipo sconosciuto: ${String(d.tipo)} (ci sono: ${TIPI_ENTITA.join(', ')})`)
  const i = indice(db)
  const ora = new Date().toISOString()
  const e: Entita = { codice: nuovoCodice(tipo, i.perCodice.keys()), tipo, nome: testo(d.nome, 'Nome'), dentro: contenitore(db, d.dentro), creata: ora, cambiata: ora }
  db.prepare('INSERT INTO mondo_entita (codice, tipo, nome, dentro, creata, cambiata) VALUES (?, ?, ?, ?, ?, ?)').run(e.codice, e.tipo, e.nome, e.dentro, e.creata, e.cambiata)
  metti(i, e)
  return e
}

/** Le entità di un tipo e/o dentro un contenitore (dentro: null = quelle in cima), in ordine di nome. */
export function elenco(db: DatabaseSync, d: { tipo?: unknown; dentro?: unknown }): Entita[] {
  const i = indice(db)
  let codici: Iterable<string>
  if (d.dentro !== undefined) {
    const dentro = contenitore(db, d.dentro)
    codici = i.perDentro.get(dentro) ?? []
  } else if (d.tipo !== undefined) codici = i.perTipo.get(d.tipo as TipoEntita) ?? []
  else codici = i.perCodice.keys()
  const tutte = [...codici].map((c) => i.perCodice.get(c)!)
  return (d.tipo !== undefined ? tutte.filter((e) => e.tipo === d.tipo) : tutte).sort((a, b) => a.nome.localeCompare(b.nome, 'it'))
}

export function cambia(db: DatabaseSync, d: { codice?: unknown; nome?: unknown; dentro?: unknown }): Entita {
  const i = indice(db)
  const vecchia = leggi(db, d.codice)
  const nuova: Entita = { ...vecchia, cambiata: new Date().toISOString() }
  if (d.nome !== undefined) nuova.nome = testo(d.nome, 'Nome')
  if (d.dentro !== undefined) {
    nuova.dentro = contenitore(db, d.dentro)
    // niente cicli: risalendo dal nuovo contenitore non si deve incontrare l'entità stessa
    for (let su = nuova.dentro; su !== null; su = i.perCodice.get(su)!.dentro) {
      if (su === vecchia.codice) throw new Errore(`${vecchia.nome} non può stare dentro sé stessa o dentro una cosa che contiene`)
    }
  }
  db.prepare('UPDATE mondo_entita SET nome = ?, dentro = ?, cambiata = ? WHERE codice = ?').run(nuova.nome, nuova.dentro, nuova.cambiata, nuova.codice)
  leva(i, vecchia); metti(i, nuova)
  return nuova
}

export function togli(db: DatabaseSync, codice: unknown): void {
  const i = indice(db)
  const e = leggi(db, codice)
  const figli = i.perDentro.get(e.codice)?.size ?? 0
  if (figli) throw new Errore(`${e.nome} contiene ${figli === 1 ? 'un\'altra entità' : `${figli} entità`}: spostale o toglile prima`)
  db.prepare('DELETE FROM mondo_entita WHERE codice = ?').run(e.codice)
  leva(i, e)
}
