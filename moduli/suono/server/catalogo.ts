// Il catalogo delle azioni del MODULO SUONO (distretto Suono, Nico 16-17/12/2026): fuori dal core di NG, col suo
// piccolo server, le sue azioni (tutte «suono.*») e le sue prove, come il Mondo 3D. Le logiche stanno qui nel back, le
// pagine mostrano e mandano azioni; il motore di resa audio (esecutore) suona nella pagina come Three.js disegna.
// Quando Nico lo approva entra nel core con la procedura di docs/core.md.

export interface Contesto { dati: string }
export interface VoceCatalogo { nome: string; descrizione: string; area: string }
export interface Azione extends VoceCatalogo { esegui(ctx: Contesto, dati: unknown): unknown }

export class Errore extends Error {}

const AZIONI = new Map<string, Azione>()

export function registraAzione(a: Azione) {
  if (!/^suono(\.[a-z]+)+$/.test(a.nome)) throw new Error(`Nome d'azione non valido: ${a.nome}`)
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
