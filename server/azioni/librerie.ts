// Le azioni dell'ANAGRAFE COMUNE DEGLI ASSET (Nico 15/12/2026, specs/010-anagrafe-asset): schede di variante, asset
// con codice fisso, revisione coi voti, crediti e censimento. Un file solo per tutte le librerie: dati/librerie.codex.

import { registraAzione } from './catalogo.ts'
import * as a from '../librerie/anagrafe.ts'
import { archivia } from '../librerie/spartiti.ts'
import { archiviaEffetto, filiera } from '../librerie/effetti-sonori.ts'
import * as ingresso from '../librerie/ingresso-audio.ts'

type Dati = Record<string, unknown>
const d = (x: unknown): Dati => (x && typeof x === 'object' ? x as Dati : {})
const area = 'Librerie'

registraAzione({ nome: 'libreria.elenco', area, descrizione: 'Le librerie del programma col prefisso dei loro codici', esegui: () => Object.entries(a.LIBRERIE).map(([id, l]) => ({ id, ...l })) })
registraAzione({ nome: 'libreria.scheda.crea', area, descrizione: 'Crea una scheda di variante con i suoi assi: { libreria, nome, assi: [{ nome, valori }] }', esegui: (c, x) => a.creaScheda(a.librerie(c.dati), d(x)) })
registraAzione({ nome: 'libreria.scheda.assi', area, descrizione: 'Cambia gli assi di una scheda; i valori tolti spariscono dagli asset: { codice, assi }', esegui: (c, x) => a.cambiaAssi(a.librerie(c.dati), d(x)) })
registraAzione({ nome: 'libreria.schede', area, descrizione: 'Le schede di variante di una libreria: { libreria }', esegui: (c, x) => a.schede(a.librerie(c.dati), d(x)) })
registraAzione({ nome: 'asset.registra', area, descrizione: 'Registra un asset col nome dell\'export; entra in revisione, usabile subito: { libreria, nome, estensione, scheda?, valori?, tag?, origine? (nostro, esterno, vecchio), fonte?, credito? }', esegui: (c, x) => a.registra(a.librerie(c.dati), d(x)) })
registraAzione({ nome: 'asset.leggi', area, descrizione: 'Un asset dal suo codice fisso o dal percorso: { codice } o { percorso }', esegui: (c, x) => d(x).percorso === undefined ? a.leggi(a.librerie(c.dati), d(x).codice) : a.daPercorso(a.librerie(c.dati), d(x).percorso) })
registraAzione({ nome: 'asset.elenco', area, descrizione: 'Gli asset di una libreria (i bocciati solo se chiesti con lo stato): { libreria, scheda?, stato?, tag? }', esegui: (c, x) => a.elenco(a.librerie(c.dati), d(x)) })
registraAzione({ nome: 'asset.cambia', area, descrizione: 'Rinomina o sposta un asset, cambia valori o tag; il codice resta: { codice, nome?, valori?, tag? }', esegui: (c, x) => a.cambia(a.librerie(c.dati), d(x)) })
registraAzione({ nome: 'asset.vota', area, descrizione: 'Un pollice su o giù a un asset in revisione (il giù con un motivo); al decimo voto decide la maggioranza: { codice, voto, motivo? }', esegui: (c, x) => a.vota(a.librerie(c.dati), d(x)) })
registraAzione({ nome: 'asset.decidi', area, descrizione: 'Il master approva o boccia subito un asset, o lo rimette in revisione: { codice, esito }', esegui: (c, x) => a.decidi(a.librerie(c.dati), d(x)) })
registraAzione({ nome: 'asset.crediti', area, descrizione: 'I crediti degli asset presi fuori e non bocciati (B12): { libreria? }', esegui: (c, x) => a.crediti(a.librerie(c.dati), d(x)) })
registraAzione({ nome: 'asset.escludi', area, descrizione: 'Mette nel censimento un asset rimasto fuori, col motivo: { libreria, fonte, nome, motivo, scheda? }', esegui: (c, x) => a.escludi(a.librerie(c.dati), d(x)) })
registraAzione({ nome: 'asset.censimento', area, descrizione: 'Il censimento di ciò che è rimasto fuori, con il riepilogo per motivo e per scheda: { libreria? }', esegui: (c, x) => a.censimento(a.librerie(c.dati), d(x)) })
registraAzione({ nome: 'spartito.archivia', area, descrizione: 'Scarica e archivia come asset uno spartito trovato con la ricerca (online o nell\'archivio scaricato): il server lo richiede alla fonte, ricontrolla la licenza, salva il file nella libreria «spartiti» e lo registra in revisione, col credito; lo stesso brano non entra due volte: { id, connessione? }', esegui: (c, x) => archivia(c, d(x)) })
registraAzione({ nome: 'effetto.archivia', area, descrizione: 'Fa entrare un effetto sonoro trovato con la ricerca dalla filiera dei 5 passi (RV8): fonte coi sinonimi e licenza ricontrollata, analisi tecnica, tag dalla lista chiusa con la sicurezza, nome NG e codice fisso, revisione; il file va nella libreria «effetti-sonori»: { id, connessione, categoria? }', esegui: (c, x) => archiviaEffetto(c, d(x)) })
registraAzione({ nome: 'asset.filiera', area, descrizione: 'I passi della filiera con cui un asset è entrato, con gli esiti (ok, dubbio, no): { codice }', esegui: (c, x) => filiera(c.dati, a.leggi(a.librerie(c.dati), d(x).codice)) })
registraAzione({ nome: 'asset.commenti', area, descrizione: 'Le note di chi ascolta e valuta un asset, prima quelle all\'asset intero poi per punto: { codice }', esegui: (c, x) => a.commenti(a.librerie(c.dati), d(x)) })
registraAzione({ nome: 'asset.commenta', area, descrizione: 'Una nota all\'asset intero o a un punto (secondi dell\'audio o battuta della partitura): { codice, testo, secondi? | battuta?, autore? }', esegui: (c, x) => a.commenta(a.librerie(c.dati), d(x)) })
registraAzione({ nome: 'asset.commento.togli', area, descrizione: 'Toglie una nota: { numero }', esegui: (c, x) => a.togliCommento(a.librerie(c.dati), d(x)) })
registraAzione({ nome: 'ingresso.leggi', area, descrizione: 'L\'Ingresso audio: gli audio da ascoltare, quelli decisi e quelli scremati in automatico, col conto per motivo' , esegui: (c) => ingresso.leggi(c.dati) })
registraAzione({ nome: 'ingresso.decidi', area, descrizione: 'Decide un audio dell\'ingresso: tieni come brano o come effetto (passa dalla filiera), scarta (censimento col motivo) o rimetti in ascolto: { id, come: brano|effetto|scarta|rimetti, categoria?, motivo? }', esegui: (c, x) => ingresso.decidi(c, d(x)) })
