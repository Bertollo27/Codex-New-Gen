// Le azioni dell'ANAGRAFE DELLE ENTITÀ (approvata da Nico il 15/12/2026, specs/002-codici-indici-database).
// Ogni azione dice su quale campagna lavora; le letture rispondono dall'indice in memoria.

import { registraAzione } from './catalogo.ts'
import { campagna } from '../db/campagna.ts'
import * as anagrafe from '../nucleo/anagrafe.ts'

type Dati = Record<string, unknown>
const d = (x: unknown): Dati => (x && typeof x === 'object' ? x as Dati : {})
const area = 'Entità'

registraAzione({ nome: 'entita.crea', area, descrizione: 'Crea un\'entità del mondo con il suo codice fisso: { campagna, tipo (pg, png, quest, luogo, ogg), nome, dentro? }', esegui: (ctx, x) => anagrafe.crea(campagna(ctx.dati, d(x).campagna), d(x)) })
registraAzione({ nome: 'entita.leggi', area, descrizione: 'Un\'entità dal suo codice fisso: { campagna, codice }', esegui: (ctx, x) => anagrafe.leggi(campagna(ctx.dati, d(x).campagna), d(x).codice) })
registraAzione({ nome: 'entita.elenco', area, descrizione: 'Le entità di un tipo e/o dentro un contenitore: { campagna, tipo?, dentro? (null = in cima) }', esegui: (ctx, x) => anagrafe.elenco(campagna(ctx.dati, d(x).campagna), d(x)) })
registraAzione({ nome: 'entita.cambia', area, descrizione: 'Rinomina o sposta un\'entità; il codice non cambia: { campagna, codice, nome?, dentro? }', esegui: (ctx, x) => anagrafe.cambia(campagna(ctx.dati, d(x).campagna), d(x)) })
registraAzione({ nome: 'entita.togli', area, descrizione: 'Toglie un\'entità che non contiene niente: { campagna, codice }', esegui: (ctx, x) => { anagrafe.togli(campagna(ctx.dati, d(x).campagna), d(x).codice); return true } })
