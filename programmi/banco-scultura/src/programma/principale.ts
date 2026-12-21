// IL PROGRAMMA (processo principale di Electron): apre la finestra, tiene l'archivio delle sculture e risponde alla
// pagina solo con le azioni per nome. I file (ricette, esempio) li legge lui: la pagina non tocca mai il disco.
import { app, BrowserWindow, dialog, ipcMain } from 'electron'
import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import { rispondi as rispondiComune } from '../../../comune/src/risposta.ts'
import type { Contesto } from '../laboratorio/archivio.ts'
import { esegui } from '../laboratorio/azioni.ts'
import { ErroreComune, INTERNO } from '../laboratorio/errori.ts'

const ctx: Contesto = { dati: process.env.SCULTURA_DATI || join(app.getPath('documents'), 'Banco di scultura') }

/** Ogni risposta alla pagina: o il risultato o l'errore col suo codice (base comune). Nessun errore si perde. */
const rispondi = <T>(f: () => T) => rispondiComune(f, INTERNO)
const leggiRicetta = (file: string) => {
  try { return JSON.parse(readFileSync(file, 'utf8')) as unknown } catch (e) { throw new ErroreComune(`La ricetta non si legge: ${(e as Error).message}`, 'BS-0001') }
}

ipcMain.handle('scultura:azione', (_e, nome: unknown, dati: unknown) => rispondi(() => {
  if (typeof nome !== 'string' || !nome.startsWith('scultura.')) throw new ErroreComune('Azione sconosciuta', 'BC-0009')
  return esegui(ctx, nome, dati)
}))

ipcMain.handle('scultura:scegli-ricetta', async (e) => {
  const w = BrowserWindow.fromWebContents(e.sender)!
  const r = await dialog.showOpenDialog(w, { title: 'Scegli una ricetta dello scultore', properties: ['openFile'], filters: [{ name: 'Ricetta dello scultore', extensions: ['json'] }] })
  if (r.canceled || !r.filePaths[0]) return { ok: true, valore: null }
  return rispondi(() => esegui(ctx, 'scultura.nuova', { ricetta: leggiRicetta(r.filePaths[0]) }))
})

ipcMain.handle('scultura:esempio', () => rispondi(() => esegui(ctx, 'scultura.nuova', { ricetta: leggiRicetta(join(import.meta.dirname, 'esempi', 'busto.json')) })))

function finestra () {
  const w = new BrowserWindow({
    width: 1500, height: 920, backgroundColor: '#15171c', title: 'Banco di scultura',
    webPreferences: { preload: join(import.meta.dirname, 'ponte.cjs'), contextIsolation: true, sandbox: true, nodeIntegration: false },
  })
  w.removeMenu()
  void w.loadFile(join(import.meta.dirname, 'pagina', 'index.html'))
}

app.whenReady().then(finestra)
app.on('window-all-closed', () => app.quit())
