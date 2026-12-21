// IL PROGRAMMA (processo principale di Electron): apre la finestra, tiene l'archivio dei fascicoli e risponde alla
// pagina solo con le azioni per nome. Il file del modello lo porta lui nella libreria (incamera) e lo legge da lì:
// la pagina riceve i byte già letti, così non tocca mai il disco.
import { app, BrowserWindow, dialog, ipcMain } from 'electron'
import { avvioConAggiornamento } from '../../../comune/src/aggiorna.ts'
import { COLORI_BANCHI } from '../../../comune/src/icona.ts'
import { readFileSync } from 'node:fs'
import { basename, join } from 'node:path'
import { catena, leggi } from '../../../comune/src/fascicolo.ts'
import { rispondi as rispondiComune, rispondiAsync, type Risposta } from '../../../comune/src/risposta.ts'
import { contesto } from '../archivio/archivio.ts'
import { esegui } from '../archivio/azioni.ts'
import { ErroreComune, INTERNO } from '../archivio/errori.ts'
import { FORMATI, fileModello, incamera } from '../archivio/libreria.ts'
import type { ModelloAperto } from '../forme/pagina.ts'
import { salvaScheletroFoto } from '../scheletro/calcolo.ts'
import { portaRiferimento } from '../bambola/riferimenti.ts'
import { ANGOLI_ZONE, LATO_ZONE, chiediCompleta, chiediGruppo, esitoCompleta, esitoGruppo, pelleVestito, scansione } from '../riconoscitore/lavoro.ts'
import { cartellaDati } from './cartella-dati.ts'
import { chiudiOfficina, lavora } from './officina.ts'
import { registraSchema, servi } from './protocollo.ts'

registraSchema()

const ctx = contesto(cartellaDati(process.env.BANCO_DATI, app.getPath('userData'), app.getPath('documents')))
const ICONA = join(import.meta.dirname, 'icona.png')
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

// SCHELETRO DALLE FOTO: l'officina fa le foto e riconosce le pose, il programma triangola e salva nel fascicolo.
ipcMain.handle('banco:scheletro-foto', (_e, codice: unknown, base: unknown) => rispondiAsync(async () => {
  if (typeof codice !== 'string') throw new ErroreComune('Codice mancante', 'BC-0001')
  if (base != null && (typeof base !== 'number' || !Number.isFinite(base))) throw new ErroreComune('Angolo di partenza non valido', 'BC-0001')
  const f = fileModello(ctx, codice), nome = basename(f)
  const foto = await lavora('foto-scheletro', { nome, byte: readFileSync(f), base: base ?? null })
  return { ...salvaScheletroFoto(ctx, { codice, nome, foto }), catena: catena(ctx, codice) }
}, INTERNO))

// 📥 PORTA UNA BAMBOLA: il file RIF scelto da Nico si controlla e si copia fra i riferimenti del Banco.
ipcMain.handle('banco:porta-bambola', async (e) => {
  const w = BrowserWindow.fromWebContents(e.sender)!
  const r = await dialog.showOpenDialog(w, { title: 'Porta una bambola di riferimento nel Banco (rif-*.json)', properties: ['openFile'], filters: [{ name: 'Bambola di riferimento', extensions: ['json'] }] })
  if (r.canceled || !r.filePaths[0]) return { ok: true, valore: null }
  return rispondi(() => portaRiferimento(ctx, readFileSync(r.filePaths[0])))
})

// PELLE E VESTITO DAL RICONOSCITORE: l'officina fa le foto (solo la prima volta), il riconoscitore residente lavora,
// la pagina ripassa finché la voce «zone» non è nel fascicolo.
ipcMain.handle('banco:pelle-vestito', (_e, codice: unknown, avvia: unknown) => rispondiAsync(async () => {
  if (typeof codice !== 'string') throw new ErroreComune('Codice mancante', 'BC-0001')
  const f = fileModello(ctx, codice), nome = basename(f)
  return pelleVestito(ctx, { codice, nome, avvia: avvia === true, foto: () => lavora('foto-zone', { nome, byte: readFileSync(f), angoli: ANGOLI_ZONE, lato: LATO_ZONE }) })
}, INTERNO))

// 🧠 COMPLETA: il campione (la scelta azzurra) va al riconoscitore; la pagina chiede l'esito finché non c'è.
ipcMain.handle('banco:completa', (_e, codice: unknown, campione: unknown) => rispondiAsync(async () => {
  if (typeof codice !== 'string') throw new ErroreComune('Codice mancante', 'BC-0001')
  const f = fileModello(ctx, codice), nome = basename(f)
  return chiediCompleta(ctx, { codice, nome, campione, foto: () => lavora('foto-zone', { nome, byte: readFileSync(f), angoli: ANGOLI_ZONE, lato: LATO_ZONE }) })
}, INTERNO))

ipcMain.handle('banco:completa-esito', (_e, codice: unknown, lavoro: unknown) => rispondi(() => {
  if (typeof codice !== 'string') throw new ErroreComune('Codice mancante', 'BC-0001')
  return esitoCompleta(ctx, { codice, lavoro })
}))

// 🔍 SCANSIONE A PEZZI: il riconoscitore legge il modello dalla libreria e propone i pezzi; la pagina ripassa.
ipcMain.handle('banco:scansione', (_e, codice: unknown, nfacce: unknown, avvia: unknown) => rispondiAsync(async () => {
  if (typeof codice !== 'string') throw new ErroreComune('Codice mancante', 'BC-0001')
  return scansione(ctx, { codice, modello: fileModello(ctx, codice), nfacce, avvia: avvia === true })
}, INTERNO))

// 🧩 PROPOSTE SUL GRUPPO: il riconoscitore guarda solo il gruppo e propone che cos'è; la pagina chiede l'esito.
ipcMain.handle('banco:gruppo', (_e, codice: unknown, nome: unknown, gruppo: unknown, nfacce: unknown) => rispondiAsync(async () => {
  if (typeof codice !== 'string') throw new ErroreComune('Codice mancante', 'BC-0001')
  return chiediGruppo(ctx, { codice, modello: fileModello(ctx, codice), nome, gruppo, nfacce })
}, INTERNO))

ipcMain.handle('banco:gruppo-esito', (_e, codice: unknown, lavoro: unknown) => rispondi(() => {
  if (typeof codice !== 'string') throw new ErroreComune('Codice mancante', 'BC-0001')
  return esitoGruppo(ctx, { codice, lavoro })
}))

function finestra () {
  const w = new BrowserWindow({
    width: 1500, height: 900, backgroundColor: '#15171c', title: 'Banco di Dissezione', icon: ICONA,
    webPreferences: { preload: join(import.meta.dirname, 'ponte.cjs'), contextIsolation: true, sandbox: true, nodeIntegration: false },
  })
  // l'officina è una finestra nascosta: chiusa quella del Banco si chiude tutto (pc2 21/12: restava acceso di nascosto)
  w.on('closed', () => { chiudiOfficina(); app.quit() })
  w.removeMenu()
  void w.loadURL('banco://app/pagina/index.html')
}

// all'apertura dall'icona: prima l'aggiornamento all'ultima versione (Nico 21/12), poi la finestra
app.whenReady().then(async () => {
  if (await avvioConAggiornamento({ app, BrowserWindow }, 'Banco di Dissezione', COLORI_BANCHI['banco-dissezione'], ICONA)) return
  servi(import.meta.dirname); finestra()
})
app.on('window-all-closed', () => { chiudiOfficina(); app.quit() })
