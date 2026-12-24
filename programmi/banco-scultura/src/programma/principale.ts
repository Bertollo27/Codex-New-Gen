// IL PROGRAMMA (processo principale di Electron): apre la finestra, tiene l'archivio delle sculture e risponde alla
// pagina solo con le azioni per nome. I file (ricette, esempio) li legge lui: la pagina non tocca mai il disco.
import { app, BrowserWindow, webContents, WebContentsView, dialog, ipcMain } from 'electron'
import { Schede } from '../../../comune/src/schede.ts'
import { appendFileSync, readFileSync } from 'node:fs'
import { join } from 'node:path'
import { rispondi as rispondiComune, rispondiAsync as rispondiAsyncComune } from '../../../comune/src/risposta.ts'
import type { Contesto } from '../laboratorio/archivio.ts'
import { avvioConAggiornamento } from '../../../comune/src/aggiorna.ts'
import { COLORI_BANCHI } from '../../../comune/src/icona.ts'
import { esegui, SPAZI_PAGINA } from '../laboratorio/azioni.ts'
import { ErroreComune, INTERNO } from '../laboratorio/errori.ts'
import { CODICE_TAVOLO, FORMATI, aggiungiStudio, aperti, leggi as leggiTavolo, nomina, nuovo as nuovoTavolo, ricordaAperti, ricordaUltimo, tavoli } from '../laboratorio/tavolo.ts'
import { cartellaDati, cartellaLibreria, programmi } from './cartella-dati.ts'
import { conBlender } from '../laboratorio/convertitore.ts'
import { avviaPorta } from './lavoro-diretto.ts'
import { avviaCopieDatate } from '../../../comune/src/copie.ts'
import { Avvisi, impostazioniAvvisi } from '../../../comune/src/avvisi.ts'
import { registra } from '../laboratorio/archivio.ts'

const ICONA = join(import.meta.dirname, 'icona.png')
// diario dell'avvio in userData\avvio.log (ultime righe): da dove ha preso i dati, cartella di lavoro, riga di comando
const diarioAvvio = (riga: string) => { try { appendFileSync(join(app.getPath('userData'), 'avvio.log'), `${new Date().toISOString()} ${riga}\n`) } catch { /* il diario non ferma il banco */ } }
diarioAvvio(`avvio ${app.getVersion()} · userData ${app.getPath('userData')} · cartella di lavoro ${process.cwd()} · ${process.argv.join(' ')}`)
const ctx: Contesto = { dati: cartellaDati(process.env.SCULTURA_DATI, app.getPath('userData'), app.getPath('documents'), diarioAvvio) }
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
  const w = cornice(e.sender)
  const r = await dialog.showOpenDialog(w, { title: 'Scegli una ricetta dello scultore', properties: ['openFile'], filters: [{ name: 'Ricetta dello scultore', extensions: ['json'] }] })
  if (r.canceled || !r.filePaths[0]) return { ok: true, valore: null }
  return rispondi(() => esegui(ctx, 'scultura.nuova', { ricetta: leggiRicetta(r.filePaths[0]) }))
})

ipcMain.handle('scultura:importa', async (e, tavolo: unknown) => {
  const w = cornice(e.sender)
  const r = await dialog.showOpenDialog(w, { title: 'Importa uno o più file dello stesso modello', properties: ['openFile', 'multiSelections'], filters: [{ name: 'Modelli 3D', extensions: FORMATI.map((f) => f.slice(1)) }] })
  if (r.canceled || !r.filePaths.length) return { ok: true, valore: null }
  return rispondiA(async () => await esegui(ctx, 'tavolo.metti', { tavolo, file: r.filePaths }))
})

ipcMain.handle('scultura:cartella-studio', async (e) => {
  const w = cornice(e.sender)
  const r = await dialog.showOpenDialog(w, { title: 'Scegli una cartella di modelli studio', properties: ['openDirectory'] })
  if (r.canceled || !r.filePaths[0]) return { ok: true, valore: null }
  return rispondi(() => aggiungiStudio(ctx, r.filePaths[0]))
})

ipcMain.handle('scultura:finestra', () => rispondi(() => { const t = nuovoTavolo(ctx); void finestra(t.codice); return t.codice }))   // Ctrl+N nella pagina = scheda nuova

ipcMain.handle('scultura:apri-tavolo', (_e, t: unknown) => rispondi(() => {
  if (typeof t !== 'string' || !CODICE_TAVOLO.test(t) || !tavoli(ctx).includes(t)) throw new ErroreComune(`Tavolo sconosciuto: ${String(t)}`, 'BS-0011')
  void finestra(t); return t
}))

ipcMain.handle('scultura:esempio', () => rispondi(() => esegui(ctx, 'scultura.nuova', { ricetta: leggiRicetta(join(import.meta.dirname, 'esempi', 'busto.json')) })))

/** L'unica finestra del banco, coi tavoli in schede come un browser (Nico 21/12: niente finestre separate). */
let schede: Schede<Electron.WebContents> | undefined
const nomeTavolo = (t: string) => { try { return leggiTavolo(ctx, t).nome ?? t } catch { return t } }
const cornice = (wc?: Electron.WebContents): BrowserWindow => (schede?.w as BrowserWindow | undefined) ?? (wc ? BrowserWindow.fromWebContents(wc) : null) ?? BrowserWindow.getAllWindows()[0]
function finestra (tavolo: string, nome?: string): Promise<Electron.WebContents> {
  if (nome !== undefined) { try { nomina(ctx, tavolo, nome) } catch { /* il nome non ferma l'apertura */ } }
  schede ??= new Schede<Electron.WebContents>({ BrowserWindow, WebContentsView, dialog, ipcMain }, {
    titolo: 'Banco di scultura',
    colore: COLORI_BANCHI['banco-scultura'],
    parametro: 'tavolo',
    icona: ICONA,
    preloadPagina: join(import.meta.dirname, 'ponte.cjs'),
    preloadStriscia: join(import.meta.dirname, 'ponte-schede.cjs'),
    pagina: join(import.meta.dirname, 'pagina', 'index.html'),
    striscia: join(import.meta.dirname, 'schede', 'schede.html'),
    nome: nomeTavolo,
    dettagli: (t) => { try { const mm = leggiTavolo(ctx, t).modelli.map((m) => m.nome); return mm.length ? mm : ['tavolo vuoto'] } catch { return [] } },
    ricorda: (aa, d) => { ricordaAperti(ctx, aa, d); ricordaUltimo(ctx, d) },
    nuova: () => nuovoTavolo(ctx).codice,
    rinomina: (t, n) => { nomina(ctx, t, n) },
    allaChiusura: () => void esci(),
  })
  const r = schede.apri(tavolo)
  if (nome !== undefined) schede.aggiorna()
  return r
}

/** All'avvio si riapre l'ultimo tavolo (o il primo, nuovo); la porta di Claude si apre insieme. */
// all'apertura dall'icona: prima l'aggiornamento all'ultima versione (Nico 21/12, base comune), poi le finestre
app.whenReady().then(async () => {
  if (await avvioConAggiornamento({ app, BrowserWindow, webContents }, 'Banco di scultura', COLORI_BANCHI['banco-scultura'], ICONA)) return
  // avvisi a Claude (base comune): le note del tavolo partono verso la casella con una foto piccola della scheda (entro i 19.000 caratteri della voce); spenti di base,
  // si accendono con «avvisi» e «casella» in impostazioni.json (la chiave sta solo lì)
  const impAvvisi = () => { try { return impostazioniAvvisi(JSON.parse(readFileSync(join(app.getPath('userData'), 'impostazioni.json'), 'utf8'))) } catch { return impostazioniAvvisi(null) } }
  const av = new Avvisi(ctx.dati, impAvvisi)
  av.avvia()
  ctx.avvisi = {
    metti: async (n) => {
      let foto: string | undefined
      try { const wc = schede?.di(n.scheda.codice); if (wc) { const im = await wc.capturePage(); foto = 'data:image/jpeg;base64,' + im.resize({ width: 360 }).toJPEG(55).toString('base64') } } catch { /* senza foto */ }
      return av.metti({ ...n, banco: { codice: 'banco-scultura', nome: 'Banco di scultura' }, foto })
    },
    elenco: () => av.elenco(),
    acceso: () => impAvvisi().acceso,
  }
  copie = avviaCopieDatate(ctx.dati, { escludi: ['porta'] }, (riga) => { try { registra(ctx, 'copie', { riga }) } catch { /* il registro non ferma la copia */ } })
  // si riaprono le schede dell'ultima volta, con davanti quella che era davanti
  const a = aperti(ctx)
  if (!a.aperti.length) void finestra(nuovoTavolo(ctx).codice)
  // le schede si aprono senza aspettare che le pagine finiscano di caricarsi: una pagina lenta (o una finestra ridotta a
  // icona, che non carica le schede nascoste) non deve fermare le altre né la porta di Claude
  else { for (const t of a.aperti) void finestra(t).catch(() => undefined); if (a.davanti) void finestra(a.davanti).catch(() => undefined) }
  avviaPorta({
    ctx,
    cartelleScript: [join(import.meta.dirname, 'script'), join(ctx.dati, 'script')],
    programmi: () => programmi(app.getPath('userData')),
    finestra: (t, n) => finestra(t ?? nuovoTavolo(ctx).codice, n),
    finestraDi: (t) => schede?.di(t),
    davanti: (t) => schede?.attiva(t),
    qualeDavanti: () => schede?.chiaveDavanti ?? '',
    cornice: () => cornice(),
    tutte: () => schede?.tutte() ?? [],
    dopoCambio: () => schede?.aggiorna(),
  })
})
// copie datate dei dati (Nico 22/12, base comune): una ogni ora e una alla chiusura; la porta di Claude resta fuori
let copie: ReturnType<typeof avviaCopieDatate> | null = null
let uscendo = false
/** L'unica uscita del programma: aspetta la copia di chiusura (anche quando si chiude l'ultima finestra). */
async function esci () {
  if (uscendo) return; uscendo = true
  try { await copie?.allaChiusura() } finally { app.exit(0) }
}
app.on('window-all-closed', () => void esci())
