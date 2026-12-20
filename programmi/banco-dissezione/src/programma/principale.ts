// IL PROGRAMMA (processo principale di Electron): apre la finestra, tiene l'archivio dei fascicoli e risponde alla
// pagina solo con le azioni per nome. Il file del modello lo porta lui nella libreria (incamera) e lo legge da lì:
// la pagina riceve i byte già letti, così non tocca mai il disco.
import { app, BrowserWindow, dialog, ipcMain } from 'electron'
import { readFileSync } from 'node:fs'
import { basename, join } from 'node:path'
import { catena, leggi } from '../../../comune/src/fascicolo.ts'
import { rispondi as rispondiComune, type Risposta } from '../../../comune/src/risposta.ts'
import { contesto } from '../archivio/archivio.ts'
import { esegui } from '../archivio/azioni.ts'
import { ErroreComune, INTERNO } from '../archivio/errori.ts'
import { FORMATI, fileModello, incamera } from '../archivio/libreria.ts'
import type { ModelloAperto } from '../forme/pagina.ts'

const ctx = contesto(process.env.BANCO_DATI || join(app.getPath('documents'), 'Banco di Dissezione'))
const MODELLI = [{ name: 'Modelli 3D', extensions: FORMATI }]

/** Ogni risposta alla pagina: o il risultato o l'errore col suo codice. Nessun errore si perde. */
const rispondi = <T>(f: () => T): Risposta<T> => rispondiComune(f, INTERNO)

/** Il modello dalla libreria, pronto per la pagina: i byte li legge il programma, la pagina non tocca il disco. */
function daLibreria (codice: string, extra: Partial<ModelloAperto> = {}): ModelloAperto {
  const f = fileModello(ctx, codice), x = leggi(ctx, codice)
  return { fascicolo: x, catena: catena(ctx, codice), nuovo: false, giaDentro: false, importate: [], nome: basename(f), contenuto: readFileSync(f), ...extra }
}

ipcMain.handle('banco:azione', (_e, nome: unknown, dati: unknown) => rispondi(() => {
  if (typeof nome !== 'string' || !nome.startsWith('banco.')) throw new ErroreComune('Azione sconosciuta', 'BC-0009')
  return esegui(ctx, nome, dati)
}))

ipcMain.handle('banco:scegli-modello', async (e) => {
  const w = BrowserWindow.fromWebContents(e.sender)!
  const r = await dialog.showOpenDialog(w, { title: 'Porta un modello 3D nella libreria del Banco', properties: ['openFile'], filters: MODELLI })
  if (r.canceled || !r.filePaths[0]) return { ok: true, valore: null }
  return rispondi(() => { const i = incamera(ctx, r.filePaths[0]); return daLibreria(i.fascicolo.codice, { nuovo: i.nuovo, giaDentro: i.giaDentro, importate: i.importate }) })
})

ipcMain.handle('banco:riapri', (_e, codice: unknown) => rispondi(() => {
  if (typeof codice !== 'string') throw new ErroreComune('Codice mancante', 'BC-0001')
  return daLibreria(codice)
}))

ipcMain.handle('banco:scegli-analisi', async (e, codice: unknown) => {
  const w = BrowserWindow.fromWebContents(e.sender)!
  const r = await dialog.showOpenDialog(w, { title: 'Importa le analisi del Banco nel browser', properties: ['openFile'], filters: [{ name: 'Analisi del Banco', extensions: ['json'] }] })
  if (r.canceled || !r.filePaths[0]) return { ok: true, valore: null }
  return rispondi(() => {
    let json: unknown
    try { json = JSON.parse(readFileSync(r.filePaths[0], 'utf8')) } catch { throw new ErroreComune('Il file non è un .banco.json leggibile', 'BD-0009') }
    return esegui(ctx, 'banco.importa', { codice, json })
  })
})

function finestra () {
  const w = new BrowserWindow({
    width: 1500, height: 900, backgroundColor: '#15171c', title: 'Banco di Dissezione',
    webPreferences: { preload: join(import.meta.dirname, 'ponte.cjs'), contextIsolation: true, sandbox: true, nodeIntegration: false },
  })
  w.removeMenu()
  void w.loadFile(join(import.meta.dirname, 'pagina', 'index.html'))
}

app.whenReady().then(finestra)
app.on('window-all-closed', () => app.quit())
