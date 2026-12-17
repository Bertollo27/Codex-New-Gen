// Le PAGINE dell'albero: per ogni schermata cosa contiene, in che ambiente sta (Storia, Officina, Tavolo: dà l'aspetto)
// e a quale nodo della mappa di progetto rimanda (📎). Le pagine non ancora progettate restano vuote con la nota
// «da progettare» e una riga su cosa saranno (dallo scheletro su Penpot, Nico 14/12/2026).
// Una voce nuova messa da Nico nel sigillo è una pagina da progettare finché non le si dà un contenuto.
// SIMULAZIONE: va nel back quando Nico approva l'ossatura delle pagine.

import { simula, Errore } from './catalogo.ts'
import { leggiNavigazione } from './navigazione.ts'
import type { Pagina, Tool, VoceNavigazione } from '../../../condiviso/tipi.ts'

/** Cosa sarà ogni pagina: il codice del nodo nella mappa di progetto e una riga presa dallo scheletro. */
const SCHELETRO: Record<string, { nodo: string; cosa: string; tool?: Tool; tab?: string; bacheca?: string }> = {
  storia: { nodo: 'pStoria', cosa: "L'ambiente della trama: dalla lore alle quest e alle schede, dal breve al generico." },
  'storia-trama': { nodo: 'pTrama', cosa: 'Dalla lore alle quest e alle schede, dal breve al generico. Da discutere.' },
  'storia-quest': { nodo: 'pQuest', cosa: 'La quest a foglie: nodi, esiti e foglie attorno (dialoghi, testi, PNG).' },
  officina: { nodo: 'pOfficina', cosa: 'Pagina-mappa coi diagrammi dei flussi di lavoro: ogni passo porta alla sua pagina.' },
  'officina-mondo': { nodo: 'pMondo', cosa: 'Mappa unificata a zoom continuo: Mondo → Atlante → Zona → Luogo, con aree, biomi e stagioni.' },
  'officina-atlante': { nodo: 'pAtlante', cosa: "Editor dell'Atlante: scala grandezza ↔ viaggio, maschere di taglia, aree per scopo, biomi e clima." },
  'officina-zona': { nodo: 'pZona', cosa: 'Editor di zone delle BM unificate: la macrozona presa dall\'Atlante divisa in zone a maniglie che si riempiono da sole di strade, edifici e natura; acque, mura con torri e porte, isole delle quest (demo approvata da Nico il 16/12).', tool: 'zone-bm' },
  'officina-luogo': { nodo: 'pLuogo', cosa: 'Editor del Luogo: la battle map dettagliata in quattro blocchi (Pianta, Arredo, Resa, Aggancio), con le richieste delle quest sempre di lato (demo approvata da Nico il 17/12).', tool: 'luogo' },
  'officina-editor': { nodo: 'pEditor', cosa: 'Contenitore degli editor: Manichini, Suono, Effetti grafici, Superfici.' },
  'officina-manichini': { nodo: 'pManichini', cosa: 'Manichini per taglia e categoria, con il loro segnalino e le animazioni.' },
  'officina-suono': { nodo: 'pSuono', cosa: "L'editor del suono: l'orchestra col direttore (strumenti, spartiti, carattere), gli effetti sonori sulle entità, i momenti clou coi brani e i crediti.", tool: 'suono' },
  'officina-effetti': { nodo: 'pEffetti', cosa: 'Libreria degli effetti e editor a strati con anteprima.' },
  'officina-superfici': { nodo: 'pSuperfici', cosa: 'La libreria delle superfici: per ora «Importa asset», una scheda di variante alla volta, con le texture a colori del Codex di prima.', tool: 'superfici' },
  'officina-glifo': { nodo: 'pGlifoOff', cosa: 'Il Glifo in Officina: in bianco, da discutere.' },
  'officina-bacheca': { nodo: 'pBachecaOff', cosa: 'La Bacheca di preparazione: la scaletta della prossima sessione, cosa manca a ogni scheda, e «Porta al tavolo».', tool: 'preparazione', bacheca: 'tavolo-bacheca' },
  'officina-scena': { nodo: 'pScenaOff', cosa: 'Raccoglie le informazioni narrative: descrizioni, testi da leggere, sensi, dialoghi preparati.' },
  'officina-scontri': { nodo: 'pScontriOff', cosa: 'Lo scontro di massima, da tarare poi al Tavolo.' },
  'officina-giocatori': { nodo: 'pGiocOff', cosa: 'Preparazione dei PG: storia, quest personali, legami, segreti, progressione.' },
  tavolo: { nodo: 'pTavolo', cosa: 'Pagina-mappa coi flussi di gioco, su un tavolo di guerra.' },
  'tavolo-mappa': { nodo: 'pMappaTav', cosa: 'La scena: le bolle al loro posto vero, i petali come icone, il fuoco comune col Glifo.', tool: 'bolle-mappa', tab: 'tavolo-glifo', bacheca: 'tavolo-bacheca' },
  'tavolo-glifo': { nodo: 'pGlifoTav', cosa: 'Le interconnessioni: bolle e petali nei loro luoghi, legami, fuoco comune con la Mappa.', tool: 'bolle-glifo', tab: 'tavolo-bacheca', bacheca: 'tavolo-bacheca' },
  'tavolo-bacheca': { nodo: 'pBachecaTav', cosa: 'La Bacheca della partita: tiene pronta la scheda del fuoco, la apre quando la chiedi e riordina da sola il registro.', tool: 'bacheca', tab: 'tavolo-mappa' },
  'tavolo-scena': { nodo: 'pScenaTav', cosa: 'Condurre la scena: testi, dialoghi, «✓ detto».' },
  'tavolo-scontri': { nodo: 'pScontriTav', cosa: 'Tarare lo scontro in pochi clic, iniziativa e turni.' },
  'tavolo-giocatori': { nodo: 'pGiocTav', cosa: 'Una riga essenziale per giocatore: da lì si apre la scheda e si agisce.' },
}

/** La strada fino alla schermata (dal primo giro), o null se non è nell'albero. */
function strada(albero: VoceNavigazione[], id: string): VoceNavigazione[] | null {
  for (const v of albero) {
    if (v.id === id) return [v]
    const sotto = strada(v.figli, id)
    if (sotto) return [v, ...sotto]
  }
  return null
}

simula({
  nome: 'pagina.leggi', area: 'Pagine', descrizione: 'Cosa contiene una pagina, il suo ambiente e il nodo della mappa di progetto',
  esegui: async (banco, d) => {
    const id = (d as { schermata?: unknown })?.schermata
    const s = typeof id === 'string' ? strada((await leggiNavigazione(banco)).albero, id) : null
    if (!s) throw new Errore('Schermata sconosciuta')
    const voce = s.at(-1)!, sch = SCHELETRO[voce.id]
    return {
      schermata: voce.id, nome: voce.nome, percorso: s.map((x) => x.nome), ambiente: s[0].id,
      stato: sch?.tool ? 'in-prova' : 'da-progettare', cosa: sch?.cosa ?? 'Pagina nuova messa nel sigillo: da progettare.',
      ...(sch ? { nodo: sch.nodo } : {}), ...(sch?.tool ? { tool: sch.tool } : {}), ...(sch?.tab ? { tab: sch.tab } : {}), ...(sch?.bacheca ? { bacheca: sch.bacheca } : {}),
    } satisfies Pagina
  },
})
