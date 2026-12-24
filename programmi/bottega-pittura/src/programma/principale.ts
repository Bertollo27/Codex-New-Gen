// IL PROGRAMMA (processo principale di Electron): apre la finestra, tiene il catalogo e risponde alla pagina solo con
// le azioni per nome. I file (pacchetti, esempi) li legge lui: la pagina non tocca mai il disco.
import { app, BrowserWindow, webContents, dialog, ipcMain, shell, WebContentsView, type WebContents } from 'electron'
import { appendFileSync, mkdirSync, readFileSync } from 'node:fs'
import { join } from 'node:path'
import { esegui } from '../catalogo/azioni.ts'
import { aggiungi, cartellaInArrivo, fileEsempio, leggiCatalogo, type Contesto } from '../catalogo/catalogo.ts'
import { esiste, leggiJson, scriviJson } from '../../../comune/src/disco.ts'
import { Schede } from '../../../comune/src/schede.ts'
import { CARTELLA_COPIE, avviaCopieDatate } from '../../../comune/src/copie.ts'
import { CHIAVE_BOTTEGA, CHIAVE_STILE } from '../forme/pagina.ts'
import { rispondi as rispondiComune } from '../../../comune/src/risposta.ts'
import { avvioConAggiornamento } from '../../../comune/src/aggiorna.ts'
import { COLORI_BANCHI } from '../../../comune/src/icona.ts'
import { ErroreComune, INTERNO } from '../catalogo/errori.ts'

const ICONA = join(import.meta.dirname, 'icona.png')
const ctx: Contesto = { dati: process.env.BOTTEGA_DATI || join(app.getPath('documents'), 'Bottega di pittura') }
// COPIE DATATE (Nico 22/12): una ogni ora di lavoro e una alla chiusura in <dati>/copie-datate, solo i file cambiati;
// fuori «in arrivo» (sono dei laboratori, la Bottega non li cambia)
const copieDatate = avviaCopieDatate(ctx.dati, { escludi: ['in-arrivo'] }, (riga) => {
  try { appendFileSync(join(ctx.dati, CARTELLA_COPIE, 'registro.txt'), `${new Date().toISOString().slice(0, 19)} ${riga}\n`) } catch { /* il registro non ferma niente */ }
})

/** Ogni risposta alla pagina: o il risultato o l'errore col suo codice (base comune). Nessun errore si perde. */
const rispondi = <T>(f: () => T) => rispondiComune(f, INTERNO)

/** Le azioni che cambiano catalogo o profili: dopo, le altre schede rileggono. */
const SCRIVONO = new Set(['bottega.aggiungi', 'bottega.togli', 'bottega.rimetti', 'bottega.versione', 'bottega.salvaProfilo', 'bottega.cancellaProfilo', 'bottega.annulla', 'bottega.ripeti'])
const avvisaAltre = (chi?: WebContents) => { for (const wc of schede?.tutte() ?? []) if (wc !== chi) wc.send('bottega:cambiato') }

ipcMain.handle('bottega:azione', (e, nome: unknown, dati: unknown) => {
  const r = rispondi(() => {
    if (typeof nome !== 'string' || !nome.startsWith('bottega.')) throw new ErroreComune('Azione sconosciuta', 'BC-0009')
    return esegui(ctx, nome, dati)
  })
  if (r.ok && typeof nome === 'string' && SCRIVONO.has(nome)) { avvisaAltre(e.sender); schede?.aggiorna() }
  return r
})

ipcMain.handle('bottega:scegli-pacchetto', async (e) => {
  const r = await dialog.showOpenDialog(schede!.w as unknown as BrowserWindow, { title: 'Scegli la cartella di uno stile validato', properties: ['openDirectory'], defaultPath: cartellaInArrivo(ctx) })
  if (r.canceled || !r.filePaths[0]) return { ok: true, valore: null }
  const x = rispondi(() => aggiungi(ctx, r.filePaths[0]))
  if (x.ok) { avvisaAltre(e.sender); schede?.aggiorna() }
  return x
})

ipcMain.handle('bottega:apri-in-scheda', (_e, codice: unknown) => rispondi(() => {
  if (typeof codice !== 'string' || !CHIAVE_STILE.test(codice)) throw new ErroreComune('Codice di stile non valido', 'BC-0001')
  void schede!.apri(codice).catch(() => undefined)
  return true
}))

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

// SCHEDE (Nico 21/12: «porta l'impostazione browser in tutti i banchi»): un'unica finestra, dentro la Bottega (il
// catalogo) e gli stili aperti ognuno nella sua scheda, come un browser (base comune, comune/src/schede.ts).
let schede: Schede<WebContents> | undefined
const FILE_SCHEDE = () => join(app.getPath('userData'), 'schede.json')
const nomeStile = (k: string) => { try { return leggiCatalogo(ctx).stili[k]?.nome ?? k } catch { return k } }

function finestra () {
  schede = new Schede<WebContents>({ BrowserWindow, WebContentsView, dialog, ipcMain }, {
    titolo: 'Bottega di pittura', colore: COLORI_BANCHI['bottega-pittura'], icona: ICONA, larghezza: 1400, altezza: 880,
    preloadPagina: join(import.meta.dirname, 'ponte.cjs'), preloadStriscia: join(import.meta.dirname, 'ponte-schede.cjs'),
    pagina: join(import.meta.dirname, 'pagina', 'index.html'), striscia: join(import.meta.dirname, 'schede', 'schede.html'),
    nome: (k) => k === CHIAVE_BOTTEGA ? 'Bottega' : nomeStile(k),
    codice: (k) => k === CHIAVE_BOTTEGA ? '' : k,
    dettagli: (k) => k === CHIAVE_BOTTEGA ? ['il catalogo degli stili'] : [`lo stile ${k} da solo`],
    nuova: () => CHIAVE_BOTTEGA,
    ricorda: (aperte, davanti) => { try { scriviJson(FILE_SCHEDE(), { aperte, davanti }) } catch { /* non ferma la Bottega */ } },
    allaChiusura: () => esci(),
  })
  const { aperte, davanti } = ricordate()
  for (const k of aperte) void schede.apri(k, k === davanti).catch(() => undefined)
}

/** Le schede aperte all'ultima chiusura (<userData>/schede.json); la Bottega c'è sempre. */
function ricordate (): { aperte: string[]; davanti: string } {
  try {
    const x = esiste(FILE_SCHEDE()) ? leggiJson<{ aperte?: unknown; davanti?: unknown }>(FILE_SCHEDE(), 'BC-0008', 'Schede') : {}
    const aperte = Array.isArray(x.aperte) ? x.aperte.filter((c): c is string => typeof c === 'string' && (c === CHIAVE_BOTTEGA || CHIAVE_STILE.test(c))) : []
    const tutte = [...new Set([CHIAVE_BOTTEGA, ...aperte])]
    return { aperte: tutte, davanti: typeof x.davanti === 'string' && tutte.includes(x.davanti) ? x.davanti : CHIAVE_BOTTEGA }
  } catch { return { aperte: [CHIAVE_BOTTEGA], davanti: CHIAVE_BOTTEGA } }
}

// all'apertura dall'icona: prima l'aggiornamento all'ultima versione (Nico 21/12), poi la finestra
app.whenReady().then(async () => {
  if (await avvioConAggiornamento({ app, BrowserWindow, webContents }, 'Bottega di pittura', COLORI_BANCHI['bottega-pittura'], ICONA)) return
  finestra()
})
app.on('window-all-closed', () => esci())

/** Uscita unica: prima la copia datata (al massimo un minuto: il programma si chiude comunque), poi via. */
let uscendo: Promise<void> | null = null
function esci () {
  uscendo ??= Promise.race([copieDatate.allaChiusura(), new Promise((r) => setTimeout(r, 60000))]).then(() => {}, () => {}).finally(() => app.quit())
}
