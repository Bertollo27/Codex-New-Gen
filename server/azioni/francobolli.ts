// I FRANCOBOLLI: gli editor e le pagine già fatti per il Codex di prima (demo comprese), ognuno con una piccola
// anteprima. Nico li piazza in Plasma dove vuole quella funzione e ci scrive sopra cosa pensava di farne:
// servono a decidere come riprendere i pezzi del vecchio mentre si costruisce il New Gen.
// L'elenco sta in server/francobolli/elenco.json; le foto in client/public/francobolli/<id>.webp.

import { existsSync, readFileSync } from 'node:fs'
import { join } from 'node:path'
import { registraAzione, Errore } from './catalogo.ts'
import type { Francobollo } from '../../condiviso/tipi.ts'

const RADICE = join(import.meta.dirname, '..', '..')
const AREE = ['Interfaccia', 'Officina', 'Tavolo', 'Mappa', 'Effetti', 'Motori', 'Audio e ambiente', 'Grafica', 'Telefono']

let elenco: Francobollo[] | null = null
/** Tutti i francobolli, letti una volta sola, con la foto quando c'è. */
export function francobolli(): Francobollo[] {
  if (elenco) return elenco
  const grezzo = JSON.parse(readFileSync(join(RADICE, 'server', 'francobolli', 'elenco.json'), 'utf8')) as Record<string, string>[]
  elenco = grezzo.map((x) => ({
    id: x.id, nome: x.nome, area: x.area, cosa: x.cosa, link: x.link,
    ...(existsSync(join(RADICE, 'client', 'public', 'francobolli', `${x.id}.webp`)) ? { immagine: `/francobolli/${x.id}.webp` } : {}),
  }))
  return elenco
}

export const francobolloEsiste = (id: string) => francobolli().some((f) => f.id === id)

registraAzione({
  nome: 'francobollo.elenco', area: 'Francobolli', descrizione: 'Gli editor e le pagine già fatti, raggruppati per area',
  esegui: () => {
    const tutti = francobolli()
    const aree = [...AREE, ...new Set(tutti.map((f) => f.area).filter((a) => !AREE.includes(a)))]
    return aree.map((area) => ({ area, francobolli: tutti.filter((f) => f.area === area) })).filter((g) => g.francobolli.length)
  },
})

registraAzione({
  nome: 'francobollo.leggi', area: 'Francobolli', descrizione: 'Un francobollo (nome, cosa fa, link alla demo, anteprima)',
  esegui: (_c, d) => {
    const id = String((d as { id?: unknown })?.id ?? '')
    const f = francobolli().find((x) => x.id === id)
    if (!f) throw new Errore(`Francobollo sconosciuto: ${id}`)
    return f
  },
})
