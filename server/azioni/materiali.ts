// Le azioni della LIBRERIA DEI MATERIALI (Nico 15/12/2026, specs/012-libreria-materiali): schede con assi e valori,
// combinazioni calcolate col loro campo d'uso, prova, copertura, scelta al tavolo, revisione e campioni misurati.
// Stanno nel file comune delle librerie (dati/librerie.codex), fuori da ogni campagna.

import { registraAzione } from './catalogo.ts'
import { librerie } from '../librerie/anagrafe.ts'
import * as m from '../librerie/materiali.ts'

type Dati = Record<string, unknown>
const d = (x: unknown): Dati => (x && typeof x === 'object' ? x as Dati : {})
const area = 'Materiali'

registraAzione({ nome: 'materiale.elenco', area, descrizione: 'I materiali della libreria: codice, nome e ricetta', esegui: (c) => m.elenco(librerie(c.dati)) })
registraAzione({ nome: 'materiale.leggi', area, descrizione: 'Un materiale con la revisione applicata, il conto delle combinazioni, la prova (errori, da fare, avvisi), le decisioni e i campioni: { materiale }', esegui: (c, x) => m.libreria(librerie(c.dati), d(x)) })
registraAzione({ nome: 'materiale.salva', area, descrizione: 'Salva una scheda nuova o cambiata; i codici ms-/mv- che mancano li dà la libreria, i valori tolti spariscono: { codice?, nome, ricetta, origine, stile, misura, dove, assi, esclusioni, sa_fare }', esegui: (c, x) => m.salva(librerie(c.dati), d(x)) })
registraAzione({ nome: 'materiale.combinazioni', area, descrizione: 'Le combinazioni valide di un materiale, ognuna col suo campo d\'uso: { materiale }', esegui: (c, x) => m.elencoCombinazioni(librerie(c.dati), d(x)) })
registraAzione({ nome: 'materiale.copertura', area, descrizione: 'Quante combinazioni servono ogni incrocio di due campi del dove (0 = buco): { materiale, righe?, colonne? }', esegui: (c, x) => m.copertura(librerie(c.dati), d(x)) })
registraAzione({ nome: 'materiale.scegli', area, descrizione: 'La combinazione per una forma in un luogo, fissa per il gruppo, con la versione A/B/C per forma: { materiale, luogo?, gruppo?, forma? }', esegui: (c, x) => m.scegli(librerie(c.dati), d(x)) })
registraAzione({ nome: 'materiale.per', area, descrizione: 'Il materiale che accetta tipo e materiale di una forma: { tipo, materiale }', esegui: (c, x) => m.schedaPer(librerie(c.dati), d(x)) })
registraAzione({ nome: 'materiale.decidi', area, descrizione: 'La revisione di un valore, che cambia per sempre la sua regola: { materiale, valore, esito: approvato|rilievo suo|fuori|da rivedere, nota? }', esegui: (c, x) => m.decidi(librerie(c.dati), d(x)) })
registraAzione({ nome: 'materiale.campioni.lavoro', area, descrizione: 'Cosa cuocere: per ogni valore la combinazione valida più vicina alla base: { materiale }', esegui: (c, x) => m.lavoroCampioni(librerie(c.dati), d(x)) })
registraAzione({ nome: 'materiale.campioni.registra', area, descrizione: 'Cosa hanno misurato i campioni appena cotti; prende il posto dei campioni di prima: { materiale, elenco: [{ valore, asse, combinazione, file, rilievo?, colore? }] }', esegui: (c, x) => m.registraCampioni(librerie(c.dati), d(x)) })
registraAzione({ nome: 'materiale.parole', area, descrizione: 'Le parole ammesse per ogni campo del dove', esegui: (c) => m.parole(librerie(c.dati)) })
registraAzione({ nome: 'materiale.parola', area, descrizione: 'Una parola nuova per un campo del dove: { campo, parola }', esegui: (c, x) => m.aggiungiParola(librerie(c.dati), d(x)) })
