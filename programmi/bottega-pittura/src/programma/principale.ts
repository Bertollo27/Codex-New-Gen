// IL PROGRAMMA (processo principale di Electron): apre la finestra, tiene il catalogo e risponde alla pagina solo con
// le azioni per nome. I file (pacchetti, esempi) li legge lui: la pagina non tocca mai il disco.
import { app, BrowserWindow, dialog, ipcMain, shell } from 'electron'
import { mkdirSync, readFileSync } from 'node:fs'
import { join } from 'node:path'
import { esegui } from '../catalogo/azioni.ts'
import { aggiungi, cartellaInArrivo, fileEsempio, type Contesto } from '../catalogo/catalogo.ts'
import { ErroreBottega } from '../catalogo/errori.ts'
import type { Risposta } from '../forme/pagina.ts'

const ctx: Contesto = { dati: process.env.BOTTEGA_DATI || join(app.getPath('documents'), 'Bottega di pittura') }

/** Ogni risposta alla pagina: o il risultato o l'errore col suo codice. Nessun errore si perde. */
function rispondi<T> (f: () => T): Risposta<T> {
  try { return { ok: true, valore: f() } } catch (e) {
    if (e instanceof ErroreBottega) return { ok: false, codice: e.codice, messaggio: e.message }
    console.error(e)
    return { ok: false, codice: 'BP-0014', messaggio: `Errore interno: ${(e as Error).message}` }
  }
}

ipcMain.handle('bottega:azione', (_e, nome: unknown, dati: unknown) => rispondi(() => {
  if (typeof nome !== 'string' || !nome.startsWith('bottega.')) throw new ErroreBottega('Azione sconosciuta', 'BP-0011')
  return esegui(ctx, nome, dati)
}))

ipcMain.handle('bottega:scegli-pacchetto', async (e) => {
  const w = BrowserWindow.fromWebContents(e.sender)!
  const r = await dialog.showOpenDialog(w, { title: 'Scegli la cartella di uno stile validato', properties: ['openDirectory'], defaultPath: cartellaInArrivo(ctx) })
  if (r.canceled || !r.filePaths[0]) return { ok: true, valore: null }
  return rispondi(() => aggiungi(ctx, r.filePaths[0]))
})

ipcMain.handle('bottega:esempio', (_e, codice: unknown, n: unknown) => rispondi(() => {
  if (typeof codice !== 'string' || typeof n !== 'number' || !Number.isInteger(n) || n < 0) throw new ErroreBottega('Esempio non valido', 'BP-0001')
  return readFileSync(fileEsempio(ctx, codice, n))
}))

ipcMain.handle('bottega:apri-in-arrivo', async () => {
  const d = cartellaInArrivo(ctx)
  mkdirSync(d, { recursive: true })
  const errore = await shell.openPath(d)
  return errore ? { ok: false, codice: 'BP-0014', messaggio: `La cartella non si apre: ${errore}` } : { ok: true, valore: d }
})

function finestra () {
  const w = new BrowserWindow({
    width: 1400, height: 880, backgroundColor: '#15171c', title: 'Bottega di pittura',
    webPreferences: { preload: join(import.meta.dirname, 'ponte.cjs'), contextIsolation: true, sandbox: true, nodeIntegration: false },
  })
  w.removeMenu()
  void w.loadFile(join(import.meta.dirname, 'pagina', 'index.html'))
}

app.whenReady().then(finestra)
app.on('window-all-closed', () => app.quit())
