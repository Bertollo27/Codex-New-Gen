// L'INGRESSO «Le mie campagne» (scheletro su Penpot, pagina «Accesso e profilo»): le campagne che si possono aprire,
// come master o come giocatore. Per ora c'è solo la campagna di prova, dove si provano le pagine.
// SIMULAZIONE: va nel back quando Nico approva l'ingresso.

import { simula, Errore } from './catalogo.ts'
import type { Campagna } from '../../../condiviso/tipi.ts'

const CAMPAGNE: Campagna[] = [
  { id: 'prova', nome: 'Campagna di prova', gioco: 'D&D 5e (2014)', ruolo: 'master', descrizione: 'Mondo di prova per provare le pagine del programma.' },
]

simula({
  nome: 'campagna.elenco', area: 'Campagne', descrizione: 'Le campagne che puoi aprire, come master o come giocatore',
  esegui: () => CAMPAGNE,
})

simula({
  nome: 'campagna.leggi', area: 'Campagne', descrizione: 'Una campagna (nome, gioco, il tuo ruolo)',
  esegui: (_b, d) => {
    const c = CAMPAGNE.find((x) => x.id === (d as { id?: unknown })?.id)
    if (!c) throw new Errore('Campagna sconosciuta')
    return c
  },
})
