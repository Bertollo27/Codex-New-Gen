// AGGIORNAMENTO ALL'AVVIO (Nico 21/12: «tutti i banchi si aggiornano in automatico all'ultima versione quando aperti da
// icona»). All'apertura il programma guarda la sua SORGENTE (la copia del repository sul PC, con git e Node) e, se in
// origin/main c'è una versione più nuova della sua, la scarica, costruisce l'installatore e lo lancia in silenzio dopo
// essersi chiuso; finita l'installazione il programma si riapre da solo. Il master non è mai bloccato: senza rete, senza
// sorgente o con un errore il programma si apre com'è, e una versione fallita non si riprova per 6 ore.
// Solo Node: la finestra d'attesa la mostra il programma (Electron) con le funzioni che passa qui.
import { execFile, spawn } from 'node:child_process'
import { existsSync, readdirSync, readFileSync, statSync } from 'node:fs'
import { join, win32 } from 'node:path'
import { esiste, leggiJson, scriviJson } from './disco.ts'

/** Il file di impostazioni dell'aggiornamento, nella cartella delle impostazioni del programma (userData di Electron). */
export interface ImpostazioniAggiornamento {
  /** la copia del repository da cui si costruisce (es. D:\NG-3D\programmi\banco-dissezione\sorgente) */
  sorgente: string
  /** la cartella del programma dentro il repository (es. programmi/banco-dissezione) */
  programma: string
  /** il ramo da seguire (di norma main) */
  ramo?: string
  /** true = non aggiornare da solo */
  spento?: boolean
}

export interface Ambiente {
  /** la versione del programma che gira */
  versione: string
  /** la cartella delle impostazioni del programma */
  impostazioni: string
  /** l'eseguibile del programma installato (per riaprirlo dopo) */
  eseguibile: string
  /** è il programma installato? (in prova da sorgente non si aggiorna) */
  installato: boolean
  /** mostra o aggiorna la finestra d'attesa */
  avvisa: (testo: string) => void
  /** comandi esterni: sostituibili nelle prove */
  esegui?: (comando: string, argomenti: string[], cartella: string, attesaMs: number) => Promise<string>
  /** lancia l'installazione dopo la chiusura: sostituibile nelle prove */
  lancia?: (installatore: string, eseguibile: string, registro?: string) => Promise<void>
  /** l'ora (ms): sostituibile nelle prove */
  adesso?: () => number
}

export type Esito = { stato: 'aggiornato'; da: string; a: string; installatore: string } | { stato: 'uguale' | 'saltato'; nota: string }

const RIPROVA_MS = 6 * 3600 * 1000
const FILE = 'aggiornamento.json', FALLITI = 'aggiornamento-falliti.json', REGISTRO = 'aggiornamento.log'

/** Confronto di versioni a numeri (0.5.10 > 0.5.9). */
export function piuNuova (a: string, b: string): boolean {
  const x = a.split('.').map((n) => parseInt(n, 10) || 0), y = b.split('.').map((n) => parseInt(n, 10) || 0)
  for (let i = 0; i < Math.max(x.length, y.length); i++) { const d = (x[i] ?? 0) - (y[i] ?? 0); if (d) return d > 0 }
  return false
}

const eseguiVero = (comando: string, argomenti: string[], cartella: string, attesaMs: number) => new Promise<string>((ok, ko) => {
  // npm e npx su Windows sono .cmd: passano dalla shell
  execFile(comando, argomenti, { cwd: cartella, timeout: attesaMs, maxBuffer: 64 * 1024 * 1024, windowsHide: true, shell: process.platform === 'win32' && /^(npm|npx)$/.test(comando) }, (e, out, err) => {
    if (e) ko(new Error(`${comando} ${argomenti.join(' ')}: ${(err || e.message).toString().trim().split('\n').slice(-3).join(' ')}`)); else ok(out.toString())
  })
})

/** Le impostazioni, o null se non ci sono (programma che non si aggiorna da solo). */
export function leggiImpostazioni (cartella: string): ImpostazioniAggiornamento | null {
  const f = join(cartella, FILE)
  if (!esiste(f)) return null
  try {
    const x = leggiJson<ImpostazioniAggiornamento>(f, 'BC-0008', 'Aggiornamento')
    return typeof x?.sorgente === 'string' && typeof x.programma === 'string' && /^[\w./-]+$/.test(x.programma) ? x : null
  } catch { return null }
}

/** L'installatore che electron-builder ha appena fatto per questa versione. */
export function trovaInstallatore (cartella: string, versione: string): string | null {
  const dir = join(cartella, 'installatore'); if (!existsSync(dir)) return null
  const l = readdirSync(dir).filter((n) => n.endsWith('.exe') && n.includes(versione)).map((n) => join(dir, n))
  l.sort((a, b) => statSync(b).mtimeMs - statSync(a).mtimeMs)
  return l[0] ?? null
}

/**
 * Controlla e, se serve, aggiorna. Con esito «aggiornato» il programma deve chiudersi subito: l'installatore parte da
 * solo appena il programma è chiuso, e poi lo riapre. Ogni altro esito: il programma si apre com'è.
 */
export async function aggiornaAllAvvio (a: Ambiente): Promise<Esito> {
  const imp = leggiImpostazioni(a.impostazioni)
  if (!imp) return { stato: 'saltato', nota: 'nessuna sorgente impostata' }
  if (imp.spento) return { stato: 'saltato', nota: 'aggiornamento spento' }
  if (!a.installato) return { stato: 'saltato', nota: 'programma in prova, non installato' }
  const run = a.esegui ?? eseguiVero, ora = (a.adesso ?? Date.now)(), ramo = imp.ramo ?? 'main'
  const git = (args: string[], ms = 60000) => run('git', args, imp.sorgente, ms)
  try {
    await git(['fetch', '--quiet', 'origin', ramo], 20000)
    const pj = JSON.parse(await git(['show', `origin/${ramo}:${imp.programma}/package.json`]))
    const nuova = String(pj.version ?? '')
    if (!piuNuova(nuova, a.versione)) return { stato: 'uguale', nota: `${a.versione} è l'ultima` }
    const falliti = leggiFalliti(a.impostazioni)
    if (falliti[nuova] && ora - falliti[nuova] < RIPROVA_MS) return { stato: 'saltato', nota: `la ${nuova} non è riuscita da poco: si riprova più tardi` }
    try {
      a.avvisa(`È uscita la versione ${nuova} (hai la ${a.versione}). La preparo: ci vuole circa un minuto…`)
      const lockPrima = await git(['rev-parse', `HEAD:${imp.programma}/package-lock.json`]).catch(() => '')
      await git(['merge', '--ff-only', '--quiet', `origin/${ramo}`])
      const lockDopo = await git(['rev-parse', `HEAD:${imp.programma}/package-lock.json`]).catch(() => '')
      const radice = (await git(['rev-parse', '--show-toplevel'])).trim()
      const cartella = join(radice, imp.programma)
      if (lockPrima.trim() !== lockDopo.trim() || !existsSync(join(cartella, 'node_modules'))) {
        a.avvisa(`Versione ${nuova}: scarico i pezzi nuovi…`); await run('npm', ['ci', '--no-audit', '--no-fund'], cartella, 15 * 60000)
      }
      a.avvisa(`Versione ${nuova}: costruisco l'installatore…`)
      await run('npm', ['run', 'installatore'], cartella, 15 * 60000)
      const exe = trovaInstallatore(cartella, nuova)
      if (!exe) throw new Error('installatore non trovato')
      a.avvisa(`Versione ${nuova} pronta: installo e riapro il programma…`)
      await (a.lancia ?? lanciaDopoLaChiusura)(exe, a.eseguibile, join(a.impostazioni, REGISTRO))
      return { stato: 'aggiornato', da: a.versione, a: nuova, installatore: exe }
    } catch (e) {
      falliti[nuova] = ora; scriviJson(join(a.impostazioni, FALLITI), falliti)
      return { stato: 'saltato', nota: `aggiornamento alla ${nuova} non riuscito: ${(e as Error).message}` }
    }
  } catch (e) {
    return { stato: 'saltato', nota: `niente controllo (rete o sorgente): ${(e as Error).message}` }
  }
}

function leggiFalliti (cartella: string): Record<string, number> {
  try { const f = join(cartella, FALLITI); return esiste(f) ? JSON.parse(readFileSync(f, 'utf8')) : {} } catch { return {} }
}

/**
 * Lo script PowerShell che aspetta la chiusura del programma (anche dei suoi processi d'aiuto, stesso eseguibile),
 * installa in silenzio nella stessa cartella e riapre il programma. Scrive tutto in `registro`
 * (aggiornamento.log nelle impostazioni), così si vede a che punto si è fermato.
 */
export function comandoInstalla (pid: number, installatore: string, eseguibile: string, registro?: string): string {
  const q = (s: string) => `'${s.replace(/'/g, "''")}'`
  return [
    ...(registro ? [`Start-Transcript -Path ${q(registro)} -Append | Out-Null`] : []),
    `Wait-Process -Id ${pid} -ErrorAction SilentlyContinue`,
    // Electron lascia processi d'aiuto con lo stesso eseguibile: si aspetta anche loro (al massimo 30 s)
    `$exe = ${q(eseguibile)}; $fine = (Get-Date).AddSeconds(30)`,
    'while ((Get-Process -ErrorAction SilentlyContinue | Where-Object { $_.Path -eq $exe }) -and (Get-Date) -lt $fine) { Start-Sleep -Milliseconds 500 }',
    'Start-Sleep -Seconds 1',
    '"installo"',
    // /D= va per ultimo e senza virgolette (regola dell'installatore NSIS)
    `$p = Start-Process -Wait -PassThru -FilePath ${q(installatore)} -ArgumentList '/S', ${q('/D=' + win32.dirname(eseguibile))}`,
    '"installatore finito, codice $($p.ExitCode)"',
    // riaperto con la sua cartella come cartella di lavoro: da WMI sarebbe System32 (scultura sul pc2, 22/12)
    `Start-Process -FilePath ${q(eseguibile)} -WorkingDirectory ${q(win32.dirname(eseguibile))}`,
    '"riaperto"',
    ...(registro ? ['Stop-Transcript | Out-Null'] : [])
  ].join('\n')
}

/** PowerShell -EncodedCommand: UTF-16LE in base64 (niente problemi di virgolette). */
export const codifica = (script: string) => Buffer.from(script, 'utf16le').toString('base64')

/**
 * Il comando che fa partire lo script FUORI dal gruppo di processi del programma, con WMI (Win32_Process.Create):
 * se il programma è stato aperto da un altro programma (Remote Control, un terminale, l'app di Claude) Windows lo
 * mette in un «job» che, alla chiusura, uccide anche i figli staccati: lo script d'installazione moriva con lui
 * (scultura 0.7.1 sul pc2, 21/12: preparata, chiusa, mai installata). Da Esplora risorse il job non c'è e andava.
 */
export function comandoLancio (script: string): string {
  const riga = `powershell.exe -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -EncodedCommand ${codifica(script)}`
  return `$r = Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{ CommandLine = '${riga}' }; if ($r.ReturnValue -ne 0) { exit 1 }`
}

/**
 * Lancia lo script staccato dal programma; risponde solo quando è davvero partito (sennò il programma non si chiude).
 * Prima con WMI (fuori dal job); se WMI non va, figlio staccato come prima.
 */
const lanciaDopoLaChiusura = (installatore: string, eseguibile: string, registro?: string) => {
  const script = comandoInstalla(process.pid, installatore, eseguibile, registro)
  const ps = ['-NoProfile', '-ExecutionPolicy', 'Bypass', '-WindowStyle', 'Hidden']
  const conWmi = () => new Promise<void>((ok, ko) => {
    execFile('powershell.exe', [...ps, '-Command', comandoLancio(script)], { timeout: 30000, windowsHide: true }, (e) => e ? ko(e) : ok())
  })
  const staccato = () => new Promise<void>((ok, ko) => {
    const c = spawn('powershell.exe', [...ps, '-EncodedCommand', codifica(script)], { detached: true, stdio: 'ignore', windowsHide: true })
    c.once('error', ko); c.once('spawn', () => { c.unref(); ok() })
  })
  return conWmi().catch(staccato)
}

export const nomeFileImpostazioni = FILE

/** Ciò che serve di Electron (passato dal programma: la base non importa Electron). */
export interface PezziElectron {
  app: { getVersion (): string; getPath (n: 'userData'): string; isPackaged: boolean; requestSingleInstanceLock (): boolean; quit (): void }
  BrowserWindow: new (o: Record<string, unknown>) => { loadURL (u: string): Promise<void>; webContents: { executeJavaScript (c: string): Promise<unknown> }; destroy (): void; isDestroyed (): boolean }
}

/**
 * Da chiamare in app.whenReady() PRIMA di aprire la finestra: true = si sta aggiornando (il programma si chiude, poi
 * l'installatore lo riapre); false = aprire la finestra normale. Con un'altra copia del programma già aperta non si
 * aggiorna (i file sono in uso). `--senza-aggiornare` fra gli argomenti salta il controllo.
 */
export async function avvioConAggiornamento (e: PezziElectron, nome: string, colore: string, icona?: string): Promise<boolean> {
  if (process.argv.includes('--senza-aggiornare') || !e.app.requestSingleInstanceLock()) return false
  let w: InstanceType<PezziElectron['BrowserWindow']> | null = null
  const avvisa = (t: string) => {
    if (!w) {
      w = new e.BrowserWindow({ width: 520, height: 170, resizable: false, minimizable: false, maximizable: false, title: nome, autoHideMenuBar: true, backgroundColor: '#1d1f24', ...(icona ? { icon: icona } : {}) })
      const html = `<!doctype html><meta charset="utf-8"><body style="margin:0;font:15px system-ui;color:#eee;background:#1d1f24;display:flex;flex-direction:column;justify-content:center;height:100vh;padding:0 24px;box-sizing:border-box;border-top:6px solid ${colore}"><b style="font-size:17px;margin-bottom:8px">${nome.replace(/[<&]/g, '')}: aggiornamento</b><div id="t"></div></body>`
      void w.loadURL('data:text/html;charset=utf-8,' + encodeURIComponent(html)).then(() => w && !w.isDestroyed() && w.webContents.executeJavaScript(`document.getElementById('t').textContent=${JSON.stringify(t)}`))
      return
    }
    if (!w.isDestroyed()) void w.webContents.executeJavaScript(`document.getElementById('t').textContent=${JSON.stringify(t)}`).catch(() => {})
  }
  const esito = await aggiornaAllAvvio({ versione: e.app.getVersion(), impostazioni: e.app.getPath('userData'), eseguibile: process.execPath, installato: e.app.isPackaged, avvisa })
  console.log(`[aggiornamento] ${esito.stato === 'aggiornato' ? `${esito.da} → ${esito.a}` : esito.nota}`)
  if (esito.stato === 'aggiornato') { e.app.quit(); return true }
  // la finestra d'attesa si chiude DOPO che il programma ha aperto la sua (sennò «tutte le finestre chiuse» lo chiude)
  const attesa = w as { isDestroyed (): boolean; destroy (): void } | null
  if (attesa) setTimeout(() => { if (!attesa.isDestroyed()) attesa.destroy() }, 1500)
  return false
}
