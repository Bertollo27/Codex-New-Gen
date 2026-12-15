// Le azioni del PROGRAMMA stesso (Nico 15/12/2026): versione installata e «Aggiorna NG» dalle Impostazioni del sigillo.
// Il server scarica, prepara e decide da solo se riavviarsi; la pagina mostra l'esito e si ricarica.

import { registraAzione } from './catalogo.ts'
import { termina } from '../accoglienza/porta.ts'
import * as sistema from '../sistema/aggiorna.ts'

const area = 'Programma'

registraAzione({ nome: 'programma.stato', area, descrizione: 'La versione installata e, una volta sola dopo un aggiornamento, cosa è cambiato', esegui: async (ctx) => ({
  versione: (await sistema.novitaLocale()).versione, cambiato: sistema.daMostrare(ctx.dati),
}) })
registraAzione({ nome: 'programma.letto', area, descrizione: 'La pagina ha mostrato cosa è cambiato con l\'ultimo aggiornamento', esegui: (ctx) => { sistema.mostrato(ctx.dati); return true } })
registraAzione({ nome: 'programma.novita', area, descrizione: 'Controlla se c\'è una versione nuova (senza cambiare niente)', esegui: () => sistema.novita() })
registraAzione({ nome: 'programma.aggiorna', area, descrizione: 'Aggiorna NG: scarica la versione nuova, la prepara e riavvia il server solo se serve (il riavvio è automatico)', esegui: async (ctx) => {
  const r = await sistema.prepara(ctx.dati)
  if (r.riavvio) sistema.riavvia(ctx.dati, Number(process.env.PORTA ?? 4500), () => termina(ctx))
  return r
} })
