// Le azioni del master per la SESSIONE e l'ACCOGLIENZA dei giocatori (approvate da Nico il 15/12/2026,
// specs/004-telefoni-al-tavolo). Le azioni dei giocatori stanno a parte (server/accoglienza/porta.ts) e passano solo
// dalla porta d'accoglienza: la porta del master resta su questo PC.

import { registraAzione, Errore } from './catalogo.ts'
import { campagna } from '../db/campagna.ts'
import * as porta from '../accoglienza/porta.ts'
import * as rubrica from '../accoglienza/rubrica.ts'
import * as partecipanti from '../accoglienza/partecipanti.ts'
import * as anagrafe from '../nucleo/anagrafe.ts'
import { emailValida } from '../centralino/smtp.ts'

type Dati = Record<string, unknown>
const d = (x: unknown): Dati => (x && typeof x === 'object' ? x as Dati : {})

registraAzione({ nome: 'sessione.stato', area: 'Sessione', descrizione: 'La sessione: aperta o chiusa, campagna, indirizzi di casa e del tunnel, dispositivi seduti', esegui: (ctx) => porta.stato(ctx) })
registraAzione({ nome: 'sessione.avvia', area: 'Sessione', descrizione: 'Avvia la sessione di una campagna: apre la porta dei giocatori (casa) e, se scelto, il tunnel: { campagna }', esegui: (ctx, x) => porta.avvia(ctx, d(x).campagna) })
registraAzione({ nome: 'sessione.termina', area: 'Sessione', descrizione: 'Termina la sessione: chiude tunnel e porta dei giocatori; i dispositivi restano ricordati', esegui: (ctx) => porta.termina(ctx) })

const area = 'Accoglienza'
registraAzione({ nome: 'accoglienza.tunnel', area, descrizione: 'Sceglie se la sessione apre anche il tunnel per i giocatori fuori casa (Tailscale): { acceso }', esegui: (ctx, x) => { rubrica.scegliTunnel(ctx, !!d(x).acceso); return porta.stato(ctx) } })
registraAzione({ nome: 'accoglienza.invito', area, descrizione: 'Crea un invito a una campagna (codice breve, 24 ore, una volta sola) e, con email, lo spedisce dalla posta del master: { campagna, pg?, email? }', async esegui(ctx, x) {
  const db = campagna(ctx.dati, d(x).campagna)
  const pg = d(x).pg ? anagrafe.leggi(db, d(x).pg) : null
  if (pg && pg.tipo !== 'pg') throw new Errore(`${pg.nome} non è un PG`)
  const email = d(x).email
  if (email !== undefined && email !== '' && !emailValida(email)) throw new Errore('Email non valida')
  const invito = rubrica.invita(ctx, d(x).campagna as string, pg?.codice ?? null)
  const spedito = email ? await porta.mandaInvito(ctx, invito, email as string) : null
  return { ...invito, indirizzi: porta.indirizzi(ctx), spedito }
} })
registraAzione({ nome: 'accoglienza.inviti', area, descrizione: 'Gli inviti ancora validi', esegui: (ctx) => rubrica.inviti(ctx) })
registraAzione({ nome: 'accoglienza.profili', area, descrizione: 'I profili dei giocatori legati a questo PC, con i loro dispositivi (confermati o in attesa)', esegui: (ctx) => rubrica.profili(ctx) })
registraAzione({ nome: 'accoglienza.email', area, descrizione: 'Scrive o toglie l\'email di un profilo (serve alle conferme dei dispositivi nuovi): { profilo, email }', esegui: (ctx, x) => rubrica.cambiaEmail(ctx, d(x).profilo, d(x).email) })
registraAzione({ nome: 'accoglienza.conferma', area, descrizione: 'Conferma a mano un dispositivo in attesa: { dispositivo }', esegui: (ctx, x) => rubrica.confermaDalMaster(ctx, d(x).dispositivo) })
registraAzione({ nome: 'accoglienza.dimentica', area, descrizione: 'Toglie un dispositivo: il suo gettone non apre più: { dispositivo }', esegui: (ctx, x) => rubrica.dimentica(ctx, d(x).dispositivo) })
registraAzione({ nome: 'accoglienza.partecipanti', area, descrizione: 'Chi gioca nella campagna: legami profilo → PG: { campagna }', esegui: (ctx, x) => partecipanti.elenco(campagna(ctx.dati, d(x).campagna)) })
registraAzione({ nome: 'accoglienza.lega', area, descrizione: 'Lega un profilo a un PG della campagna, per sempre: { campagna, profilo, pg }', esegui: (ctx, x) => partecipanti.lega(campagna(ctx.dati, d(x).campagna), rubrica.profilo(ctx, d(x).profilo).codice, d(x).pg) })
registraAzione({ nome: 'accoglienza.slega', area, descrizione: 'Toglie un legame profilo → PG: { campagna, profilo, pg? }', esegui: (ctx, x) => partecipanti.slega(campagna(ctx.dati, d(x).campagna), d(x).profilo, d(x).pg) })
