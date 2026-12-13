// Il CATALOGO DELLE AZIONI: l'unica porta fra interfaccia e programma. Ogni cosa che il programma sa fare è
// un'azione con un nome («luogo.crea»), una descrizione e la sua esecuzione qui nel server. L'interfaccia non calcola:
// manda il nome dell'azione e i dati, e mostra quello che torna.

import type { DatabaseSync } from 'node:sqlite'
import type { VoceCatalogo } from '../../condiviso/tipi.ts'

export interface Contesto { db: DatabaseSync; dati: string }
export interface Azione extends VoceCatalogo { esegui(ctx: Contesto, dati: unknown): unknown }

export class Errore extends Error {}

const AZIONI = new Map<string, Azione>()

export function registraAzione(a: Azione) {
  if (!/^[a-z]+(\.[a-z]+)+$/.test(a.nome)) throw new Error(`Nome d'azione non valido: ${a.nome}`)
  if (AZIONI.has(a.nome)) throw new Error(`Azione già registrata: ${a.nome}`)
  AZIONI.set(a.nome, a)
}

export function catalogo(): VoceCatalogo[] {
  return [...AZIONI.values()].map(({ nome, descrizione, area }) => ({ nome, descrizione, area })).sort((a, b) => a.nome.localeCompare(b.nome))
}

export function esegui(ctx: Contesto, nome: string, dati: unknown): unknown {
  const a = AZIONI.get(nome)
  if (!a) throw new Errore(`Azione sconosciuta: ${nome}`)
  return a.esegui(ctx, dati)
}
