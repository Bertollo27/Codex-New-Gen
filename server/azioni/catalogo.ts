// Il CATALOGO DELLE AZIONI VERE: qui entrano SOLO i processi definitivi, riscritti quando Nico approva la pagina
// che li usa (metodo del 13/12/2026, docs/metodo.md). Ogni azione ha un nome («luogo.crea»), una descrizione e la sua
// esecuzione nel server. Quando un'azione arriva qui, la sua simulazione in client/src/simulazioni/ si cancella.
// Le azioni si registrano nei loro file, elencati in indice.ts. Prima azione vera: la legenda delle icone (14/12/2026).

import type { VoceCatalogo } from '../../condiviso/tipi.ts'

export interface Contesto { dati: string }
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
