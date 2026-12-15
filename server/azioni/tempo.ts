// Le azioni del MOTORE DEL TEMPO (approvato da Nico il 15/12/2026, specs/007-motore-tempo). Le regole (scatto, conferme,
// calendario, fasce) passano da motore.regole/ritocca/profilo (motore «tempo»); «Riporta indietro» è motore.annulla.

import { registraAzione } from './catalogo.ts'
import { campagna } from '../db/campagna.ts'
import * as tempo from '../tempo/tempo.ts'

type Dati = Record<string, unknown>
const d = (x: unknown): Dati => (x && typeof x === 'object' ? x as Dati : {})
const db = (ctx: { dati: string }, x: unknown) => campagna(ctx.dati, d(x).campagna)
const area = 'Tempo'

registraAzione({ nome: 'tempo.orologi', area, descrizione: 'L\'orologio del mondo e quelli dei PG in differita, col calendario e lo scatto: { campagna }', esegui: (ctx, x) => tempo.orologi(db(ctx, x)) })
registraAzione({ nome: 'tempo.anteprima', area, descrizione: 'Cosa succede facendo passare il tempo, senza scrivere (il pop-up): { campagna, chi? (PG), minuti | fino: { fase } o { anno?, mese?, giorno?, fase? }, genere?, motivo? }', esegui: (ctx, x) => tempo.anteprima(db(ctx, x), d(x)) })
registraAzione({ nome: 'tempo.scorri', area, descrizione: 'Fa passare il tempo al mondo o a un gruppo di PG: { campagna, chi?, minuti | fino, genere?, motivo? }', esegui: (ctx, x) => tempo.scorri(db(ctx, x), d(x)) })
registraAzione({ nome: 'tempo.imposta', area, descrizione: 'La Mano del master: mette l\'ora che vuole, anche indietro: { campagna, chi?, data: { anno, mese, giorno, ora, minuto } }', esegui: (ctx, x) => tempo.imposta(db(ctx, x), d(x)) })
registraAzione({ nome: 'tempo.riallinea', area, descrizione: 'Un PG in differita torna a seguire l\'ora del mondo: { campagna, pg }', esegui: (ctx, x) => tempo.riallinea(db(ctx, x), d(x).pg) })
