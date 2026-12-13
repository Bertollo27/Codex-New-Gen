// I FRANCOBOLLI: gli editor e le pagine già fatti per il Codex di prima (demo comprese), ognuno con una piccola
// anteprima. Nico li piazza in Plasma dove vuole quella funzione e ci scrive sopra cosa pensava di farne:
// servono a decidere come riprendere i pezzi del vecchio. Elenco in francobolli.json, foto in client/public/francobolli/.
// SIMULAZIONE: attrezzo del metodo, sparisce quando tutti i pezzi sono ripresi.

import { simula, Errore } from './catalogo.ts'
import elenco from './francobolli.json' with { type: 'json' }
import type { Francobollo } from '../../../condiviso/tipi.ts'

const AREE = ['Interfaccia', 'Officina', 'Tavolo', 'Mappa', 'Effetti', 'Motori', 'Audio e ambiente', 'Grafica', 'Telefono']
const tutti = elenco as Francobollo[]

export const francobolloEsiste = (id: string) => tutti.some((f) => f.id === id)

simula({
  nome: 'francobollo.elenco', area: 'Francobolli', descrizione: 'Gli editor e le pagine già fatti, raggruppati per area',
  esegui: () => {
    const aree = [...AREE, ...new Set(tutti.map((f) => f.area).filter((a) => !AREE.includes(a)))]
    return aree.map((area) => ({ area, francobolli: tutti.filter((f) => f.area === area) })).filter((g) => g.francobolli.length)
  },
})

simula({
  nome: 'francobollo.leggi', area: 'Francobolli', descrizione: 'Un francobollo (nome, cosa fa, link alla demo, anteprima)',
  esegui: (_b, d) => {
    const id = String((d as { id?: unknown })?.id ?? '')
    const f = tutti.find((x) => x.id === id)
    if (!f) throw new Errore(`Francobollo sconosciuto: ${id}`)
    return f
  },
})
