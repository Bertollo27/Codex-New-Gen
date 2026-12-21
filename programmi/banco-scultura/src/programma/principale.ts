// IL PROGRAMMA (processo principale di Electron): apre la finestra, tiene l'archivio delle sculture e risponde alla
// pagina solo con le azioni per nome. I file (ricette, esempio) li legge lui: la pagina non tocca mai il disco.
import { app, BrowserWindow, dialog, ipcMain } from 'electron'
import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import { rispondi as rispondiComune, rispondiAsync as rispondiAsyncComune } from '../../../comune/src/risposta.ts'
import type { Contesto } from '../laboratorio/archivio.ts'
import { avvioConAggiornamento } from '../../../comune/src/aggiorna.ts'
import { COLORI_BANCHI } from '../../../comune/src/icona.ts'
import { esegui, SPAZI_PAGINA } from '../laboratorio/azioni.ts'
import { ErroreComune, INTERNO } from '../laboratorio/errori.ts'
import { CODICE_TAVOLO, FORMATI, aggiungiStudio, nuovo as nuovoTavolo, ricordaUltimo, tavoli, ultimo } from '../laboratorio/tavolo.ts'
import { cartellaDati, cartellaLibreria, programmi } from './cartella-dati.ts'
import { conBlender } from '../laboratorio/convertitore.ts'
import { avviaPorta } from './lavoro-diretto.ts'

const ICONA = join(import.meta.dirname, 'icona.png')
const ctx: Contesto = { dati: cartellaDati(process.env.SCULTURA_DATI, app.getPath('userData'), app.getPath('documents')) }
ctx.libreria = cartellaLibreria(process.env.SCULTURA_LIBRERIA, app.getPath('userData'), ctx.dati)
// ogni file 3D entra nel nostro .glb (Nico 21/12): converte il Blender di impostazioni.json
ctx.converti = conBlender(() => programmi(app.getPath('userData')).blender, join(import.meta.dirname, 'script'))

/** Ogni risposta alla pagina: o il risultato o l'errore col suo codice (base comune). Nessun errore si perde. */
const rispondi = <T>(f: () => T) => rispondiComune(f, INTERNO)
const rispondiA = <T>(f: () => Promise<T>) => rispondiAsyncComune(f, INTERNO)   // le azioni dei solidi sono asincrone (manifold)
const leggiRicetta = (file: string) => {
  try { return JSON.parse(readFileSync(file, 'utf8')) as unknown } catch (e) { throw new ErroreComune(`La ricetta non si legge: ${(e as Error).message}`, 'BS-0001') }
}

ipcMain.handle('scultura:azione', (_e, nome: unknown, dati: unknown) => rispondiA(async () => {
  if (typeof nome !== 'string' || !SPAZI_PAGINA.test(nome)) throw new ErroreComune('Azione sconosciuta', 'BC-0009')
  return esegui(ctx, nome, dati)
}))

ipcMain.handle('scultura:scegli-ricetta', async (e) => {
  const w = BrowserWindow.fromWebContents(e.sender)!
  const r = await dialog.showOpenDialog(w, { title: 'Scegli una ricetta dello scultore', properties: ['openFile'], filters: [{ name: 'Ricetta dello scultore', extensions: ['json'] }] })
  if (r.canceled || !r.filePaths[0]) return { ok: true, valore: null }
  return rispondi(() => esegui(ctx, 'scultura.nuova', { ricetta: leggiRicetta(r.filePaths[0]) }))
})

ipcMain.handle('scultura:importa', async (e, tavolo: unknown) => {
  const w = BrowserWindow.fromWebContents(e.sender)!
  const r = await dialog.showOpenDialog(w, { title: 'Importa uno o più file dello stesso modello', properties: ['openFile', 'multiSelections'], filters: [{ name: 'Modelli 3D', extensions: FORMATI.map((f) => f.slice(1)) }] })
  if (r.canceled || !r.filePaths.length) return { ok: true, valore: null }
  return rispondiA(async () => await esegui(ctx, 'tavolo.metti', { tavolo, file: r.filePaths }))
})

ipcMain.handle('scultura:cartella-studio', async (e) => {
  const w = BrowserWindow.fromWebContents(e.sender)!
  const r = await dialog.showOpenDialog(w, { title: 'Scegli una cartella di modelli studio', properties: ['openDirectory'] })
  if (r.canceled || !r.filePaths[0]) return { ok: true, valore: null }
  return rispondi(() => aggiungiStudio(ctx, r.filePaths[0]))
})

ipcMain.handle('scultura:finestra', () => rispondi(() => { const t = nuovoTavolo(ctx); void finestra(t.codice); return t.codice }))

ipcMain.handle('scultura:apri-tavolo', (_e, t: unknown) => rispondi(() => {
  if (typeof t !== 'string' || !CODICE_TAVOLO.test(t) || !tavoli(ctx).includes(t)) throw new ErroreComune(`Tavolo sconosciuto: ${String(t)}`, 'BS-0011')
  void finestra(t); return t
}))

ipcMain.handle('scultura:esempio', () => rispondi(() => esegui(ctx, 'scultura.nuova', { ricetta: leggiRicetta(join(import.meta.dirname, 'esempi', 'busto.json')) })))

/** Una finestra del banco col suo tavolo: più finestre insieme, come le schede di un browser. Se il tavolo ha già la
 *  sua finestra, si porta davanti quella. */
const finestre = new Map<string, BrowserWindow>()
function finestra (tavolo: string): Promise<BrowserWindow> {
  const c = finestre.get(tavolo)
  if (c && !c.isDestroyed()) { c.show(); c.focus(); return Promise.resolve(c) }
  const w = new BrowserWindow({
    width: 1500, height: 920, backgroundColor: '#15171c', icon: ICONA, title: `Banco di scultura · ${tavolo}`,
    webPreferences: { preload: join(import.meta.dirname, 'ponte.cjs'), contextIsolation: true, sandbox: true, nodeIntegration: false, backgroundThrottling: false },
  })
  w.removeMenu(); finestre.set(tavolo, w)
  w.on('page-title-updated', (e) => e.preventDefault())
  w.on('focus', () => { try { ricordaUltimo(ctx, tavolo) } catch { /* non ferma la finestra */ } })
  try { ricordaUltimo(ctx, tavolo) } catch { /* idem */ }
  w.on('closed', () => { if (finestre.get(tavolo) === w) finestre.delete(tavolo) })
  return w.loadFile(join(import.meta.dirname, 'pagina', 'index.html'), { query: { tavolo } }).then(() => w)
}

/** All'avvio si riapre l'ultimo tavolo (o il primo, nuovo); la porta di Claude si apre insieme. */
// all'apertura dall'icona: prima l'aggiornamento all'ultima versione (Nico 21/12, base comune), poi le finestre
app.whenReady().then(async () => {
  if (await avvioConAggiornamento({ app, BrowserWindow }, 'Banco di scultura', COLORI_BANCHI['banco-scultura'], ICONA)) return
  void finestra(ultimo(ctx) ?? nuovoTavolo(ctx).codice)
  avviaPorta({
    ctx,
    cartelleScript: [join(import.meta.dirname, 'script'), join(ctx.dati, 'script')],
    programmi: () => programmi(app.getPath('userData')),
    finestra: (t) => finestra(t ?? nuovoTavolo(ctx).codice),
    finestraDi: (t) => { const w = finestre.get(t); return w && !w.isDestroyed() ? w : undefined },
  })
})
app.on('window-all-closed', () => app.quit())
