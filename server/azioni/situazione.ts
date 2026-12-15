// Le azioni della SCHEDA DELLE VARIABILI (approvata da Nico il 15/12/2026, specs/006-scheda-variabili).
// Registro e Annulla passano dalle azioni del nucleo (motore.registro e motore.annulla, motore «situazione»).

import { registraAzione } from './catalogo.ts'
import { campagna } from '../db/campagna.ts'
import * as situazione from '../nucleo/situazione.ts'

type Dati = Record<string, unknown>
const d = (x: unknown): Dati => (x && typeof x === 'object' ? x as Dati : {})
const db = (ctx: { dati: string }, x: unknown) => campagna(ctx.dati, d(x).campagna)
const area = 'Situazione'

registraAzione({ nome: 'situazione.assi', area, descrizione: 'Il vocabolario della campagna: assi, parole, madri, base: { campagna }', esegui: (ctx, x) => situazione.assi(db(ctx, x)) })
registraAzione({ nome: 'situazione.asse', area, descrizione: 'Crea o cambia un asse: { campagna, nome, parole, madri?, base? }; le parole usate non si tolgono', esegui: (ctx, x) => situazione.scriviAsse(db(ctx, x), d(x)) })
registraAzione({ nome: 'situazione.asse.togli', area, descrizione: 'Toglie un asse che nessuno usa: { campagna, nome }', esegui: (ctx, x) => situazione.togliAsse(db(ctx, x), d(x).nome) })
registraAzione({ nome: 'situazione.leggi', area, descrizione: 'La situazione di un\'entità, ereditata dai contenitori, con l\'origine di ogni parola; stagione e ora per il PG «per»: { campagna, entita, per? }', esegui: (ctx, x) => situazione.leggi(db(ctx, x), d(x).entita, d(x).per) })
registraAzione({ nome: 'situazione.scrivi', area, descrizione: 'Scrive la parola di un asse su un\'entità (vale per tutto ciò che contiene); parola vuota = torna ereditata: { campagna, entita, asse, parola, intensita? }', esegui: (ctx, x) => situazione.scrivi(db(ctx, x), d(x)) })
registraAzione({ nome: 'situazione.forza', area, descrizione: 'Forzatura veloce al tavolo, fino alla scadenza: { campagna, entita, asse, parola, intensita?, fine?, motivo? }', esegui: (ctx, x) => situazione.forza(db(ctx, x), d(x)) })
registraAzione({ nome: 'situazione.forza.togli', area, descrizione: 'Toglie una forzatura prima della scadenza: { campagna, codice }', esegui: (ctx, x) => situazione.togliForzatura(db(ctx, x), d(x).codice) })
registraAzione({ nome: 'situazione.forzature', area, descrizione: 'Le forzature del tavolo ancora valide: { campagna }', esegui: (ctx, x) => situazione.forzature(db(ctx, x)) })
