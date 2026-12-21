// L'OFFICINA vista dal programma: apre la finestra nascosta al primo lavoro, le manda i lavori uno per volta e aspetta
// l'esito con un tempo massimo. Se la finestra si chiude o non risponde, il lavoro finisce con un errore col codice.
import { BrowserWindow, ipcMain } from 'electron'
import { join } from 'node:path'
import { ErroreComune } from '../archivio/errori.ts'

let finestra: BrowserWindow | null = null
let pronta: Promise<void> | null = null
let prossimo = 1
const attese = new Map<number, { ok: (v: unknown) => void; no: (e: Error) => void }>()

ipcMain.on('officina:esito', (_e, id: number, r: { ok: boolean; valore?: unknown; messaggio?: string }) => {
  const a = attese.get(id); if (!a) return
  attese.delete(id)
  if (r.ok) a.ok(r.valore); else a.no(new ErroreComune(`L'officina si è fermata: ${r.messaggio}`, 'BD-0016'))
})

function apri (): Promise<void> {
  if (finestra && !finestra.isDestroyed() && pronta) return pronta
  finestra = new BrowserWindow({ show: false, width: 700, height: 700, webPreferences: { preload: join(import.meta.dirname, 'ponte-officina.cjs'), contextIsolation: true, sandbox: true, nodeIntegration: false, backgroundThrottling: false } })
  const f = finestra
  pronta = new Promise<void>((ok, no) => {
    ipcMain.once('officina:pronta', () => ok())
    f.webContents.once('did-fail-load', (_e, _c, testo) => no(new ErroreComune(`L'officina non si apre: ${testo}`, 'BD-0016')))
  })
  f.on('closed', () => { finestra = null; pronta = null; for (const [id, a] of attese) { attese.delete(id); a.no(new ErroreComune("L'officina si è chiusa", 'BD-0016')) } })
  void f.loadURL('banco://app/officina/index.html')
  return pronta
}

/** Manda un lavoro all'officina e ne aspetta l'esito (al massimo «ms» millisecondi). */
export async function lavora<T> (tipo: string, dati: unknown, ms = 300_000): Promise<T> {
  await apri()
  const id = prossimo++
  return new Promise<T>((ok, no) => {
    const t = setTimeout(() => { attese.delete(id); no(new ErroreComune(`L'officina non ha finito in ${ms / 1000} s`, 'BD-0016')) }, ms)
    attese.set(id, { ok: (v) => { clearTimeout(t); ok(v as T) }, no: (e) => { clearTimeout(t); no(e) } })
    finestra!.webContents.send('officina:lavoro', id, tipo, dati)
  })
}

export function chiudiOfficina () { if (finestra && !finestra.isDestroyed()) finestra.destroy() }
