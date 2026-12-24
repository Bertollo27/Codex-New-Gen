// IL PROGRAMMA (processo principale di Electron): un'unica finestra coi tavoli in schede come un browser (base
// comune), l'archivio dei tavoli e la porta di Claude. La pagina chiede tutto per nome: non tocca mai il disco.
import { app, BrowserWindow, webContents, WebContentsView, dialog, ipcMain, type WebContents } from 'electron'
import { appendFileSync } from 'node:fs'
import { join } from 'node:path'
import { avvioConAggiornamento } from '../../../comune/src/aggiorna.ts'
import { CARTELLA_COPIE, avviaCopieDatate } from '../../../comune/src/copie.ts'
import { COLORI_BANCHI } from '../../../comune/src/icona.ts'
import { rispondi } from '../../../comune/src/risposta.ts'
import { Schede } from '../../../comune/src/schede.ts'
import type { Contesto } from '../laboratorio/archivio.ts'
import { esegui, SPAZI_PAGINA } from '../laboratorio/azioni.ts'
import { ErroreComune, INTERNO } from '../laboratorio/errori.ts'
import * as T from '../laboratorio/tavolo.ts'
import { cartellaDati, radici } from './impostazioni.ts'
import { avviaPorta } from './lavoro-diretto.ts'

const NOME = 'Banco dei movimenti'
const COLORE = COLORI_BANCHI['banco-movimenti']
const ICONA = join(import.meta.dirname, 'icona.png')
const dati = cartellaDati(process.env.MOVIMENTI_DATI, app.getPath('userData'), app.getPath('documents'))
const ctx: Contesto = { dati, radici: radici(process.env.MOVIMENTI_LIBRERIA, app.getPath('userData'), dati, join(import.meta.dirname, 'esempi', 'effetti')) }

// COPIE DATATE (base comune, Nico 22/12): una ogni ora e una alla chiusura in <dati>/copie-datate, solo i file
// cambiati; fuori la porta (comandi e foto di passaggio). Il banco salva tutto subito: non ha lavoro non salvato.
const copieDatate = avviaCopieDatate(dati, { escludi: ['porta'] }, (riga) => {
  try { appendFileSync(join(dati, CARTELLA_COPIE, 'registro.txt'), `${new Date().toISOString().slice(0, 19)} ${riga}\n`) } catch { /* il registro non ferma niente */ }
})
let uscendo: Promise<void> | undefined
const esci = () => { uscendo ??= Promise.race([copieDatate.allaChiusura(), new Promise((r) => setTimeout(r, 60000))]).then(() => {}, () => {}).finally(() => app.exit(0)); return uscendo }

let schede: Schede<WebContents> | undefined
const attendiFoto = new Map<string, (dataUrl: string) => void>()
ipcMain.on('movimenti:foto', (_e, r: unknown, png: unknown) => {
  if (typeof r !== 'string' || typeof png !== 'string' || !png.startsWith('data:image/png;base64,')) return
  attendiFoto.get(r)?.(png); attendiFoto.delete(r)
})
// le schede dietro o una finestra coperta continuano a disegnare: la foto della porta e l'orologio non si fermano
app.commandLine.appendSwitch('disable-backgrounding-occluded-windows')
const nomeTavolo = (t: string) => { try { return T.leggi(ctx, t).nome ?? t } catch { return t } }

ipcMain.handle('movimenti:azione', (_e, nome: unknown, d: unknown) => rispondi(() => {
  if (typeof nome !== 'string' || !SPAZI_PAGINA.test(nome)) throw new ErroreComune('Azione sconosciuta', 'BC-0009')
  const v = esegui(ctx, nome, d)
  if (nome === 'tavolo.nome') schede?.aggiorna()
  return v
}, INTERNO))

ipcMain.handle('movimenti:scegli-file', async (_e, tavolo: unknown) => {
  const r = await dialog.showOpenDialog(schede!.w as unknown as BrowserWindow, { title: 'Metti sul tavolo modelli o effetti', properties: ['openFile', 'multiSelections'], filters: [{ name: 'Modelli ed effetti', extensions: ['glb', 'gltf', 'vrm', 'bvh', 'json'] }] })
  if (r.canceled || !r.filePaths.length) return { ok: true, valore: [] }
  return rispondi(() => r.filePaths.map((f) => T.metti(ctx, tavolo, f)), INTERNO)
})

ipcMain.handle('movimenti:nuova-scheda', () => rispondi(() => { void apri(T.nuovo(ctx).codice); return true }, INTERNO))

function apri (tavolo: string, davanti = true) {
  schede ??= new Schede<WebContents>({ BrowserWindow, WebContentsView, dialog, ipcMain }, {
    titolo: NOME,
    colore: COLORE,
    icona: ICONA,
    preloadPagina: join(import.meta.dirname, 'ponte.cjs'),
    preloadStriscia: join(import.meta.dirname, 'ponte-schede.cjs'),
    pagina: join(import.meta.dirname, 'pagina', 'index.html'),
    striscia: join(import.meta.dirname, 'schede', 'schede.html'),
    parametro: 'tavolo',
    nome: nomeTavolo,
    codice: (t) => t,
    dettagli: (t) => { try { const e = T.leggi(ctx, t).elementi; return e.length ? e.map((x) => x.nome) : ['tavolo vuoto'] } catch { return [] } },
    ricorda: (aa, d) => { try { T.ricordaAperti(ctx, aa, d) } catch { /* non ferma le schede */ } },
    nuova: () => T.nuovo(ctx).codice,
    rinomina: (t, n) => { T.nomina(ctx, t, n) },
    allaChiusura: () => void esci(),
  })
  return schede.apri(tavolo, davanti)
}

// all'apertura dall'icona: prima l'aggiornamento all'ultima versione (base comune), poi la finestra
app.whenReady().then(async () => {
  if (await avvioConAggiornamento({ app, BrowserWindow, webContents }, NOME, COLORE, ICONA)) return
  const a = T.aperti(ctx)
  if (!a.aperti.length) await apri(T.nuovo(ctx, 'Primo tavolo').codice)
  else { for (const t of a.aperti) await apri(t, false).catch(() => undefined); if (a.davanti) schede?.attiva(a.davanti) }
  avviaPorta({
    ctx,
    scheda: (t, d) => apri(t, d),
    di: (t) => schede?.di(t),
    davanti: (t) => schede?.attiva(t),
    cornice: () => schede?.w as unknown as BrowserWindow | undefined,
    tutte: () => schede?.tutte() ?? [],
    dopoCambio: () => schede?.aggiorna(),
    attendiFoto,
  })
})
app.on('window-all-closed', () => void esci())
