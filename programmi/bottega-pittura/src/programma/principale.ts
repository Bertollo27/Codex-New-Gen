// IL PROGRAMMA (processo principale di Electron): apre la finestra, tiene il catalogo e risponde alla pagina solo con
// le azioni per nome. I file (pacchetti, esempi) li legge lui: la pagina non tocca mai il disco.
import { app, BrowserWindow, dialog, ipcMain, shell } from 'electron'
import { mkdirSync, readFileSync } from 'node:fs'
import { join } from 'node:path'
import { esegui } from '../catalogo/azioni.ts'
import { aggiungi, cartellaInArrivo, fileEsempio, type Contesto } from '../catalogo/catalogo.ts'
import { rispondi as rispondiComune } from '../../../comune/src/risposta.ts'
import { avvioConAggiornamento } from '../../../comune/src/aggiorna.ts'
import { COLORI_BANCHI } from '../../../comune/src/icona.ts'
import { ErroreComune, INTERNO } from '../catalogo/errori.ts'

const ICONA = join(import.meta.dirname, 'icona.png')
const ctx: Contesto = { dati: process.env.BOTTEGA_DATI || join(app.getPath('documents'), 'Bottega di pittura') }

/** Ogni risposta alla pagina: o il risultato o l'errore col suo codice (base comune). Nessun errore si perde. */
const rispondi = <T>(f: () => T) => rispondiComune(f, INTERNO)

ipcMain.handle('bottega:azione', (_e, nome: unknown, dati: unknown) => rispondi(() => {
  if (typeof nome !== 'string' || !nome.startsWith('bottega.')) throw new ErroreComune('Azione sconosciuta', 'BC-0009')
  return esegui(ctx, nome, dati)
}))

ipcMain.handle('bottega:scegli-pacchetto', async (e) => {
  const w = BrowserWindow.fromWebContents(e.sender)!
  const r = await dialog.showOpenDialog(w, { title: 'Scegli la cartella di uno stile validato', properties: ['openDirectory'], defaultPath: cartellaInArrivo(ctx) })
  if (r.canceled || !r.filePaths[0]) return { ok: true, valore: null }
  return rispondi(() => aggiungi(ctx, r.filePaths[0]))
})

ipcMain.handle('bottega:esempio', (_e, codice: unknown, n: unknown) => rispondi(() => {
  if (typeof codice !== 'string' || typeof n !== 'number' || !Number.isInteger(n) || n < 0) throw new ErroreComune('Esempio non valido', 'BC-0001')
  return readFileSync(fileEsempio(ctx, codice, n))
}))

ipcMain.handle('bottega:apri-in-arrivo', async () => {
  const d = cartellaInArrivo(ctx)
  mkdirSync(d, { recursive: true })
  const errore = await shell.openPath(d)
  return rispondi(() => { if (errore) throw new ErroreComune(`La cartella non si apre: ${errore}`, INTERNO); return d })
})

function finestra () {
  const w = new BrowserWindow({
    width: 1400, height: 880, backgroundColor: '#15171c', title: 'Bottega di pittura', icon: ICONA,
    webPreferences: { preload: join(import.meta.dirname, 'ponte.cjs'), contextIsolation: true, sandbox: true, nodeIntegration: false },
  })
  w.removeMenu()
  void w.loadFile(join(import.meta.dirname, 'pagina', 'index.html'))
}

// all'apertura dall'icona: prima l'aggiornamento all'ultima versione (Nico 21/12), poi la finestra
app.whenReady().then(async () => {
  if (await avvioConAggiornamento({ app, BrowserWindow }, 'Bottega di pittura', COLORI_BANCHI['bottega-pittura'], ICONA)) return
  finestra()
})
app.on('window-all-closed', () => app.quit())
