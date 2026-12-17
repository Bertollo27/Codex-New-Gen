// Le azioni del NUCLEO COMUNE DEI MOTORI (approvato da Nico il 15/12/2026, specs/003-nucleo-motori): impostazioni a
// matrioska con profili, ritocchi della campagna, della scheda (permanenti) e del tavolo (veloci), registro con Annulla.
// Le userà il pannello dei motori nelle Impostazioni e la Mano del master al Tavolo.

import { esegui, registraAzione, type Contesto } from './catalogo.ts'
import { campagna } from '../db/campagna.ts'
import * as nucleo from '../nucleo/motori.ts'

type Dati = Record<string, unknown>
const d = (x: unknown): Dati => (x && typeof x === 'object' ? x as Dati : {})
const area = 'Motori'
const db = (dati: string, x: unknown) => campagna(dati, d(x).campagna)

registraAzione({ nome: 'motore.elenco', area, descrizione: 'I motori iscritti al nucleo e le scadenze dei ritocchi veloci', esegui: () => ({ motori: nucleo.motori(), scadenze: nucleo.scadenze() }) })
registraAzione({ nome: 'motore.regole', area, descrizione: 'Le regole di un motore con l\'origine di ogni valore: { campagna, motore, voce? }', esegui: (ctx, x) => nucleo.regoleDi(db(ctx.dati, x), d(x).motore, { voce: d(x).voce }) })
registraAzione({ nome: 'motore.profilo', area, descrizione: 'Sceglie il profilo di un blocco (\'\' = base) e toglie scelte e ritocchi sotto: { campagna, motore, blocco, profilo }', esegui: (ctx, x) => nucleo.scegliProfilo(db(ctx.dati, x), d(x)) })
registraAzione({ nome: 'motore.ritocca', area, descrizione: 'Ritocca una voce per tutta la campagna (valore null = torna al profilo): { campagna, motore, percorso, valore }', esegui: (ctx, x) => nucleo.ritoccaCampagna(db(ctx.dati, x), d(x)) })
registraAzione({ nome: 'motore.salva', area, descrizione: 'Salva con un nome i valori attuali di un blocco come profilo nuovo: { campagna, motore, blocco, nome, descrizione? }', esegui: (ctx, x) => nucleo.salvaProfilo(db(ctx.dati, x), d(x)) })
registraAzione({ nome: 'motore.togli', area, descrizione: 'Toglie un profilo della campagna: { campagna, motore, profilo }', esegui: (ctx, x) => nucleo.togliProfilo(db(ctx.dati, x), d(x)) })
registraAzione({ nome: 'motore.scheda', area, descrizione: 'Ritocco permanente di una scheda (valore null = torna alla campagna): { campagna, motore, voce, percorso, valore, motivo? }', esegui: (ctx, x) => nucleo.ritoccaScheda(db(ctx.dati, x), d(x)) })
registraAzione({ nome: 'motore.veloce', area, descrizione: 'Ritocco veloce al tavolo, scade da solo: { campagna, motore, percorso, valore, voce?, fine?, motivo? }', esegui: (ctx, x) => nucleo.ritoccoVeloce(db(ctx.dati, x), d(x)) })
registraAzione({ nome: 'motore.programma', area, descrizione: '↺ Torna al programma: toglie un ritocco veloce: { campagna, codice }', esegui: (ctx, x) => nucleo.togliVeloce(db(ctx.dati, x), d(x)) })
registraAzione({ nome: 'motore.registro', area, descrizione: 'Il registro dei cambi dei motori: { campagna, motore?, voce?, limite? }', esegui: (ctx, x) => nucleo.registro(db(ctx.dati, x), d(x)) })
registraAzione({ nome: 'motore.annulla', area, descrizione: 'Annulla un\'azione del registro: { campagna, numero }', esegui: (ctx, x) => nucleo.annulla(db(ctx.dati, x), d(x)) })
registraAzione({ nome: 'motore.annulla.ultima', area, descrizione: 'Maiusc+⌫: annulla l\'ultima azione attiva e dice da quale schermata era partita: { campagna }', esegui: (ctx, x) => nucleo.annullaUltima(db(ctx.dati, x)) })

/** Un'azione chiesta da una pagina: se porta una campagna, le righe che scrive nel registro ricordano la schermata
 *  da cui è partita (dove), così Maiusc+⌫ ci riporta lì. Una schermata non valida non si segna. */
export function eseguiDa(ctx: Contesto, nome: string, dati: unknown, dove: unknown): unknown {
  const c = d(dati).campagna
  if (typeof dove !== 'string' || !/^[a-z0-9][a-z0-9-]{0,79}$/.test(dove) || typeof c !== 'string') return esegui(ctx, nome, dati)
  return nucleo.segnaDove(campagna(ctx.dati, c), dove, () => esegui(ctx, nome, dati))
}
