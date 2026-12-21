// IL CONTESTO del banco: dove stanno i dati, le cartelle da sfogliare e l'ora (finta nelle prove). Più il registro
// di tutto ciò che cambia, una riga per fatto, come negli altri banchi.
//   <dati>/tavoli/TAV-0001.json   <dati>/registro.jsonl   <dati>/porta/{entrata,uscita,fatti}/
import { join } from 'node:path'
import { aggiungiRiga } from '../../../comune/src/disco.ts'

/** Una cartella da sfogliare nella colonna della libreria: la libreria dei modelli su D:, gli archetipi animabili… */
export interface Radice { nome: string; cartella: string }

export interface Contesto {
  dati: string
  radici: Radice[]           // in ordine: la prima è la libreria dei modelli
  adesso?: () => string
}
export const ora = (ctx: Contesto) => ctx.adesso?.() ?? new Date().toISOString()
export function registra (ctx: Contesto, cosa: string, dati: Record<string, unknown>) { aggiungiRiga(join(ctx.dati, 'registro.jsonl'), { quando: ora(ctx), cosa, ...dati }) }
