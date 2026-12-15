// Le azioni di CASSAFORTE e CENTRALINO (approvate da Nico il 15/12/2026, specs/001-cassaforte-centralino).
// Il pannello «Connessioni» delle Impostazioni e gli editor degli asset le chiamano per nome. Nessuna risponde
// con il valore di una chiave: le chiavi entrano (collega, cambia) ma non escono mai.

import { registraAzione } from './catalogo.ts'
import * as centralino from '../centralino/centralino.ts'

type Dati = Record<string, unknown>
const d = (x: unknown): Dati => (x && typeof x === 'object' ? x as Dati : {})
const area = 'Centralino'

registraAzione({ nome: 'cassaforte.elenco', area, descrizione: 'Le chiavi custodite: codice, nome, connessione che la usa, ultimo cambio, se si apre ancora. Mai il valore', esegui: (ctx) => centralino.chiavi(ctx) })
registraAzione({ nome: 'centralino.servizi', area, descrizione: 'I servizi che il centralino sa chiamare: spine, online o locale, se chiedono una chiave', esegui: (ctx) => centralino.elencoServizi(ctx) })
registraAzione({ nome: 'centralino.connessioni', area, descrizione: 'Il registro delle connessioni: servizio, spine servite, chiave, indirizzo, accesa, ultimo uso ed esito', esegui: (ctx) => centralino.connessioni(ctx) })
registraAzione({ nome: 'centralino.collega', area, descrizione: 'Collega un servizio: { servizio, chiave? (va in cassaforte), indirizzo? (programmi locali), spine?, nome? }', esegui: (ctx, x) => centralino.collega(ctx, d(x)) })
registraAzione({ nome: 'centralino.cambia', area, descrizione: 'Cambia una connessione: { codice, accesa?, chiave?, indirizzo?, spine?, nome? }', esegui: (ctx, x) => centralino.cambia(ctx, d(x)) })
registraAzione({ nome: 'centralino.scollega', area, descrizione: 'Toglie una connessione e la sua chiave dalla cassaforte: { codice }', esegui: (ctx, x) => centralino.scollega(ctx, d(x).codice) })
registraAzione({ nome: 'centralino.prova', area, descrizione: 'Prova se una connessione risponde e ne annota l\'esito: { codice }', esegui: (ctx, x) => centralino.prova(ctx, d(x).codice) })
registraAzione({ nome: 'centralino.cerca', area, descrizione: 'Ricerca comune su una spina (suoni, immagini, modelli-3d): { spina, parole, tag? }; solo licenze ammesse, crediti scritti', esegui: (ctx, x) => centralino.cerca(ctx, d(x)) })
registraAzione({ nome: 'centralino.registro', area, descrizione: 'Le ultime operazioni del centralino, mai con le chiavi', esegui: (ctx) => centralino.registro(ctx) })
registraAzione({ nome: 'centralino.scarta', area, descrizione: 'Scarta per sempre un asset: le ricerche future non lo restituiscono più: { servizio, id, titolo? }', esegui: (ctx, x) => centralino.scarta(ctx, d(x)) })
registraAzione({ nome: 'centralino.scarti', area, descrizione: 'Gli asset scartati per sempre', esegui: (ctx) => centralino.scarti(ctx) })
registraAzione({ nome: 'centralino.riprendi', area, descrizione: 'Toglie uno scarto: l\'asset torna nelle ricerche: { servizio, id }', esegui: (ctx, x) => centralino.riprendi(ctx, d(x)) })
