// Le azioni del REGISTRO DELLE LENTEZZE (Nico 17/12/2026): soglie d'avviso, segnare un'attesa lenta, classifica.
import { registraAzione } from './catalogo.ts'
import * as lentezze from '../nucleo/lentezze.ts'

const area = 'Velocità'
registraAzione({ nome: 'lentezza.soglie', area, descrizione: 'Le soglie d\'avviso per tipo d\'attesa, in millisecondi: { azione, anteprima, grosso }', esegui: () => lentezze.SOGLIE_AVVISO_MS })
registraAzione({ nome: 'lentezza.segna', area, descrizione: 'Segna un\'attesa finita; entra nel registro solo se ha superato la soglia del suo tipo: { cosa, tipo, durataMs, dispositivo }', esegui: (ctx, x) => lentezze.segna(ctx.dati, x) })
registraAzione({ nome: 'lentezza.classifica', area, descrizione: 'I pezzi più lenti degli ultimi 30 giorni: prima chi fa perdere più tempo: { quanti? }', esegui: (ctx, x) => {
  const q = (x as { quanti?: unknown } | undefined)?.quanti
  return lentezze.classifica(lentezze.leggi(ctx.dati), typeof q === 'number' && Number.isInteger(q) && q > 0 && q <= 100 ? q : 10)
} })
