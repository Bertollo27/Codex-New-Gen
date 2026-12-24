// IL PROGRAMMA (processo principale di Electron): un'unica finestra con le scene in schede come un browser (base
// comune). La pagina chiede tutto per nome; il motore dei modelli lo chiama solo il programma.
import { app, BrowserWindow, webContents, WebContentsView, dialog, ipcMain, type WebContents } from 'electron'
import { existsSync, readFileSync } from 'node:fs'
import { join } from 'node:path'
import { avvioConAggiornamento } from '../../../comune/src/aggiorna.ts'
import { scriviJson } from '../../../comune/src/disco.ts'
import { rispondi } from '../../../comune/src/risposta.ts'
import { Schede } from '../../../comune/src/schede.ts'
import { esegui, SPAZI_PAGINA, type Ambiente } from '../laboratorio/azioni.ts'
import { ErroreComune, INTERNO } from '../laboratorio/errori.ts'
import * as R from '../laboratorio/regia.ts'
import { cartellaDati, cartellaRegole, motore } from './impostazioni.ts'

const NOME = 'Banco della scena'
export const COLORE = '#8a5a2b'          // legno: i banchi hanno lo stesso simbolo e un colore ciascuno
const ICONA = join(import.meta.dirname, 'icona.png')
const utente = app.getPath('userData')
const dati = cartellaDati(process.env.SCENA_DATI, utente, app.getPath('documents'))
const leggiMotore = () => motore({ python: process.env.SCENA_PYTHON, motore: process.env.SCENA_MOTORE }, utente)
const ctx: R.Contesto = { dati, motore: leggiMotore, partenza: join(import.meta.dirname, 'scena-di-partenza') }

let schede: Schede<WebContents> | undefined
const amb: Ambiente = {
  ctx,
  regole: () => cartellaRegole(leggiMotore()),
  avvisa: (n) => { schede?.di(n.chiave)?.send('scena:notizia', n) },
}

ipcMain.handle('scena:azione', (_e, nome: unknown, d: unknown) => rispondi(() => {
  if (typeof nome !== 'string' || !SPAZI_PAGINA.test(nome)) throw new ErroreComune('Azione sconosciuta', 'BC-0009')
  return esegui(amb, nome, d)
}, INTERNO))

const nomeScena = (c: string) => { try { return R.scena(ctx, c).nome } catch { return c } }
let aperte: string[] = [], davanti = ''
const ricordati = join(dati, 'aperte.json')

function apri (chiave: string, primo = true) {
  schede ??= new Schede<WebContents>({ BrowserWindow, WebContentsView, dialog, ipcMain }, {
    titolo: NOME,
    colore: COLORE,
    icona: ICONA,
    preloadPagina: join(import.meta.dirname, 'ponte.cjs'),
    preloadStriscia: join(import.meta.dirname, 'ponte-schede.cjs'),
    pagina: join(import.meta.dirname, 'pagina', 'index.html'),
    striscia: join(import.meta.dirname, 'schede', 'schede.html'),
    parametro: 'scena',
    nome: nomeScena,
    codice: (c) => { try { const r = R.scena(ctx, c).ricetta; return `seme ${r.seme}` } catch { return c } },
    ricorda: (aa, d) => { aperte = aa; davanti = d; try { scriviAperte() } catch { /* non ferma le schede */ } },
    nuova: () => R.nuovaChiave(ctx),
    rinomina: (c, n) => { R.rinomina(ctx, c, n) },
    chiusa: (c) => R.fermaScheda(c),
    allaChiusura: () => { R.fermaTutto(); app.exit(0) },
  })
  return schede.apri(chiave, primo)
}

function scriviAperte () { scriviJson(ricordati, { aperte, davanti }) }
function leggiAperte (): { aperte: string[]; davanti?: string } {
  try { if (existsSync(ricordati)) { const d = JSON.parse(readFileSync(ricordati, 'utf8')); if (Array.isArray(d.aperte)) return d } } catch { /* si riparte */ }
  return { aperte: [] }
}

// all'apertura dall'icona: prima l'aggiornamento all'ultima versione (base comune), poi la finestra
app.whenReady().then(async () => {
  if (await avvioConAggiornamento({ app, BrowserWindow, webContents }, NOME, COLORE, ICONA)) return
  const a = leggiAperte()
  if (!a.aperte.length) await apri(R.RICETTA_DI_PARTENZA)
  else { for (const c of a.aperte) await apri(c, false).catch(() => undefined); schede?.attiva(a.davanti ?? a.aperte[0]!) }
})
app.on('window-all-closed', () => { R.fermaTutto(); app.exit(0) })
