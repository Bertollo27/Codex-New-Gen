// Il catalogo delle azioni del MODULO MONDO 3D. Il modulo vive fuori dal core di NG (Nico 15/12/2026): ha il suo
// piccolo server, le sue azioni (tutte «mondo3d.*») e le sue prove. Le regole sono quelle di NG: le logiche stanno
// qui nel back, le pagine mostrano e mandano azioni. Quando Nico lo approva entra nel core con la procedura di
// docs/core.md e queste azioni passano nel catalogo di server/azioni/.

export interface Contesto { dati: string }
export interface VoceCatalogo { nome: string; descrizione: string; area: string }
export interface Azione extends VoceCatalogo { esegui(ctx: Contesto, dati: unknown): unknown }

// Errore viene dalla lingua comune: una sola classe con codice fisso in tutto il programma (condiviso/errori.ts).
import { Errore } from '../../../condiviso/errori.ts'
export { Errore }

const AZIONI = new Map<string, Azione>()

export function registraAzione(a: Azione) {
  if (!/^mondo3d(\.[a-z]+)+$/.test(a.nome)) throw new Error(`Nome d'azione non valido: ${a.nome}`)
  if (AZIONI.has(a.nome)) throw new Error(`Azione già registrata: ${a.nome}`)
  AZIONI.set(a.nome, a)
}

export function catalogo(): VoceCatalogo[] {
  return [...AZIONI.values()].map(({ nome, descrizione, area }) => ({ nome, descrizione, area })).sort((a, b) => a.nome.localeCompare(b.nome))
}

export function esegui(ctx: Contesto, nome: string, dati: unknown): unknown {
  const a = AZIONI.get(nome)
  if (!a) throw new Errore(`Azione sconosciuta: ${nome}`, 'NG-0001')
  return a.esegui(ctx, dati)
}
