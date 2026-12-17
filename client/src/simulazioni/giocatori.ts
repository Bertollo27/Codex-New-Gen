// I GIOCATORI AL TAVOLO visti dal telecomando (Nico 15/12/2026, specs/012-telecomando): chi è seduto, il suo PG, i PF,
// lo stato della connessione e le richieste al master (bloccato = rosso, mano alzata = giallo; il rosso vince sempre).
// Il mondo è quello neutro del tool a bolle: i PG e le entità sono le sue bolle.
// SIMULAZIONE: va nel back quando i telefoni porteranno PF e richieste (oggi l'accoglienza sa solo chi è seduto).

import { simula } from './catalogo.ts'

// La forma della risposta: entra in condiviso/tipi.ts (core) quando l'azione passa al back; fino ad allora la pagina
// ne tiene una copia (client/src/telecomando/Giocatori.tsx).
interface Richiesta { tipo: 'blocco' | 'mano'; testo: string; entita?: string }
interface GiocatoreAlTavolo {
  profilo: string; nome: string; pg: string | null; nomePg: string | null; pf: { ora: number; max: number } | null
  connessione: 'collegato' | 'distratto' | 'assente'; dispositivo: string; richieste: Richiesta[]
}

const GIOCATORI: GiocatoreAlTavolo[] = [
  { profilo: 'pf-0001', nome: 'Giocatore 1', pg: 'pg-1', nomePg: 'PG 1', pf: { ora: 9, max: 24 }, connessione: 'collegato', dispositivo: 'telefono',
    richieste: [{ tipo: 'mano', testo: 'Vorrebbe parlare col PNG 1' }, { tipo: 'blocco', testo: 'Prova ad aprire l\'Oggetto 1: aspetta te', entita: 'o-1' }] },
  { profilo: 'pf-0002', nome: 'Giocatore 2', pg: 'pg-2', nomePg: 'PG 2', pf: { ora: 20, max: 20 }, connessione: 'collegato', dispositivo: 'tablet',
    richieste: [{ tipo: 'mano', testo: 'Chiede se può riposare' }] },
  { profilo: 'pf-0003', nome: 'Giocatore 3', pg: null, nomePg: null, pf: null, connessione: 'distratto', dispositivo: 'telefono', richieste: [] },
]

simula({
  nome: 'tavolo.giocatori', area: 'Tavolo', descrizione: 'I giocatori seduti al tavolo: PG, PF, connessione e richieste al master',
  esegui: () => GIOCATORI,
})
