// AGGIORNAMENTO DEI BANCHI (Nico 21/12: «tutti i banchi si aggiornano in automatico all'ultima versione quando aperti da
// icona»; 24/12: «le installazioni sono molto lente»). Il programma si apre SUBITO con la versione che ha. Poco dopo, in
// sottofondo e a bassa priorità (il portatile è debole), guarda la sua SORGENTE (la copia del repository sul PC, con git
// e Node) e, se in origin/main c'è una versione più nuova, la prepara: scarica, costruisce la cartella del programma
// senza installatore («npm run pacchetto»: niente compressione) e la copia accanto a quella installata
// («<cartella>.nuova»). Uno script staccato aspetta la chiusura del programma e scambia le due cartelle con due
// spostamenti (un attimo); se il secondo non riesce rimette la cartella di prima, che resta sempre apribile. La volta
// dopo si apre la versione nuova. Senza «pacchetto», o con la cartella del programma non scrivibile, si costruisce
// l'installatore e lo script lo lancia in silenzio alla chiusura (come prima, ma senza far aspettare all'apertura).
// Il master non è mai bloccato: senza rete, senza sorgente o con un errore non succede niente, e una versione fallita
// non si riprova per 6 ore.
import { execFile, spawn, type ChildProcess } from 'node:child_process'
import { accessSync, constants as fsc, existsSync, readdirSync, readFileSync, rmSync, statSync } from 'node:fs'
import { constants as osc, setPriority } from 'node:os'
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
  /** il processo del programma: lo script aspetta che finisca */
  pid?: number
  /** messaggi per il registro (facoltativo) */
  avvisa?: (testo: string) => void
  /** comandi esterni: sostituibili nelle prove */
  esegui?: (comando: string, argomenti: string[], cartella: string, attesaMs: number) => Promise<string>
  /** lancia lo script che lavora dopo la chiusura: sostituibile nelle prove */
  lancia?: (script: string) => Promise<void>
  /** copia una cartella in un'altra (robocopy a bassa priorità): sostituibile nelle prove */
  copia?: (da: string, a: string) => Promise<void>
  /** la cartella che contiene il programma installato è scrivibile? sostituibile nelle prove */
  scrivibile?: (cartella: string) => boolean
  /** l'ora (ms): sostituibile nelle prove */
  adesso?: () => number
}

/** nuova: c'è una versione più nuova ma non si è potuta preparare (la finestra lo dice, non resta in silenzio). */
export type Esito = { stato: 'pronto'; da: string; a: string; modo: 'cartella' | 'installatore'; percorso: string } | { stato: 'uguale' | 'saltato'; nota: string; nuova?: string }

/** File che un programma rigenera da sé girando (Python compilato): se sono tracciati nel repository e cambiati,
 *  bloccherebbero l'unione; si rimettono com'erano. Nient'altro si tocca: una modifica vera ferma l'aggiornamento. */
export const RIGENERATI = /(^|\/)__pycache__\/|\.py[co]$/
export function soloRigenerati (modificati: string[]): string[] { return modificati.filter((f) => RIGENERATI.test(f.replace(/\\/g, '/'))) }

const RIPROVA_MS = 6 * 3600 * 1000
const FILE = 'aggiornamento.json', FALLITI = 'aggiornamento-falliti.json', REGISTRO = 'aggiornamento.log', PRONTO = 'aggiornamento-pronto.json'

/** Confronto di versioni a numeri (0.5.10 > 0.5.9). */
export function piuNuova (a: string, b: string): boolean {
  const x = a.split('.').map((n) => parseInt(n, 10) || 0), y = b.split('.').map((n) => parseInt(n, 10) || 0)
  for (let i = 0; i < Math.max(x.length, y.length); i++) { const d = (x[i] ?? 0) - (y[i] ?? 0); if (d) return d > 0 }
  return false
}

/** Un processo a bassa priorità: i suoi figli (npm, electron-builder) la ereditano, il programma resta svelto. */
function piano (c: ChildProcess) { try { if (c.pid) setPriority(c.pid, osc.priority.PRIORITY_LOW) } catch { /* non si può: va com'è */ } }

const eseguiVero = (comando: string, argomenti: string[], cartella: string, attesaMs: number) => new Promise<string>((ok, ko) => {
  // npm e npx su Windows sono .cmd: passano dalla shell
  piano(execFile(comando, argomenti, { cwd: cartella, timeout: attesaMs, maxBuffer: 64 * 1024 * 1024, windowsHide: true, shell: process.platform === 'win32' && /^(npm|npx)$/.test(comando) }, (e, out, err) => {
    if (e) ko(new Error(`${comando} ${argomenti.join(' ')}: ${(err || e.message).toString().trim().split('\n').slice(-3).join(' ')}`)); else ok(out.toString())
  }))
})

/** robocopy /MIR a bassa priorità: copia solo ciò che manca o è cambiato; i codici sotto 8 sono riusciti. */
const copiaVera = (da: string, a: string) => new Promise<void>((ok, ko) => {
  const c = spawn('robocopy', [da, a, '/MIR', '/NFL', '/NDL', '/NJH', '/NJS', '/NP', '/R:2', '/W:1'], { windowsHide: true, stdio: 'ignore' })
  piano(c); c.once('error', ko); c.once('exit', (n) => (n ?? 16) < 8 ? ok() : ko(new Error(`robocopy: codice ${n}`)))
})

const scrivibileVera = (cartella: string) => { try { accessSync(cartella, fsc.W_OK); return true } catch { return false } }

/** Le impostazioni, o null se non ci sono (programma che non si aggiorna da solo). */
export function leggiImpostazioni (cartella: string): ImpostazioniAggiornamento | null {
  const f = join(cartella, FILE)
  if (!esiste(f)) return null
  try {
    const x = leggiJson<ImpostazioniAggiornamento>(f, 'BC-0008', 'Aggiornamento')
    return typeof x?.sorgente === 'string' && typeof x.programma === 'string' && /^[\w./-]+$/.test(x.programma) ? x : null
  } catch { return null }
}

/** Nella cartella degli installatori restano solo gli ultimi `tieni` Setup (148 MB l'uno): gli altri si tolgono. */
export function pulisciInstallatori (cartella: string, tieni = 2): string[] {
  const dir = join(cartella, 'installatore'); if (!existsSync(dir)) return []
  const l = readdirSync(dir).filter((n) => /\.exe(\.blockmap)?$/i.test(n)).map((n) => join(dir, n))
  const exe = l.filter((f) => /\.exe$/i.test(f)).sort((a, b) => statSync(b).mtimeMs - statSync(a).mtimeMs).slice(tieni)
  const via = l.filter((f) => exe.some((e) => f === e || f === e + '.blockmap'))
  for (const f of via) { try { rmSync(f, { force: true }) } catch { /* in uso: alla prossima */ } }
  return via
}

/** L'installatore che electron-builder ha appena fatto per questa versione. */
export function trovaInstallatore (cartella: string, versione: string): string | null {
  const dir = join(cartella, 'installatore'); if (!existsSync(dir)) return null
  const l = readdirSync(dir).filter((n) => n.endsWith('.exe') && n.includes(versione)).map((n) => join(dir, n))
  l.sort((a, b) => statSync(b).mtimeMs - statSync(a).mtimeMs)
  return l[0] ?? null
}

/**
 * In sottofondo: se in origin/main c'è una versione più nuova, la prepara e lancia lo script che la mette al posto di
 * quella installata appena il programma si chiude. Non chiude e non ferma niente: il programma continua com'è.
 */
export async function preparaInSottofondo (a: Ambiente): Promise<Esito> {
  const imp = leggiImpostazioni(a.impostazioni)
  if (!imp) return { stato: 'saltato', nota: 'nessuna sorgente impostata' }
  if (imp.spento) return { stato: 'saltato', nota: 'aggiornamento spento' }
  if (!a.installato) return { stato: 'saltato', nota: 'programma in prova, non installato' }
  const run = a.esegui ?? eseguiVero, ora = (a.adesso ?? Date.now)(), ramo = imp.ramo ?? 'main', dice = a.avvisa ?? (() => {})
  const git = (args: string[], ms = 60000) => run('git', args, imp.sorgente, ms)
  const casa = win32.dirname(a.eseguibile), nuovaCasa = casa + '.nuova', registro = join(a.impostazioni, REGISTRO), pid = a.pid ?? process.pid
  try {
    await git(['fetch', '--quiet', 'origin', ramo], 20000)
    const pj = JSON.parse(await git(['show', `origin/${ramo}:${imp.programma}/package.json`]))
    const nuova = String(pj.version ?? '')
    if (!piuNuova(nuova, a.versione)) return { stato: 'uguale', nota: `${a.versione} è l'ultima` }
    const falliti = leggiFalliti(a.impostazioni)
    if (falliti[nuova] && ora - falliti[nuova] < RIPROVA_MS) return { stato: 'saltato', nuova, nota: `la ${nuova} non è riuscita da poco: si riprova più tardi` }
    // già preparata in un'apertura di prima (e non ancora scambiata): basta rilanciare lo script per questo processo
    const pronto = leggiPronto(a.impostazioni)
    if (pronto?.versione === nuova && existsSync(pronto.percorso)) {
      await (a.lancia ?? lanciaStaccato)(pronto.modo === 'cartella' ? comandoScambio(pid, a.eseguibile, pronto.percorso, registro) : comandoInstalla(pid, pronto.percorso, a.eseguibile, registro, false))
      return { stato: 'pronto', da: a.versione, a: nuova, modo: pronto.modo, percorso: pronto.percorso }
    }
    try {
      dice(`versione ${nuova}: la preparo in sottofondo`)
      const lockPrima = await git(['rev-parse', `HEAD:${imp.programma}/package-lock.json`]).catch(() => '')
      const rigenerati = soloRigenerati((await git(['ls-files', '-m']).catch(() => '')).split(/\r?\n/).map((x) => x.trim()).filter(Boolean))
      if (rigenerati.length) { dice(`rimetto ${rigenerati.length} file rigenerati (__pycache__) prima di unire`); await git(['checkout', '--', ...rigenerati]) }
      await git(['merge', '--ff-only', '--quiet', `origin/${ramo}`])
      const lockDopo = await git(['rev-parse', `HEAD:${imp.programma}/package-lock.json`]).catch(() => '')
      const radice = (await git(['rev-parse', '--show-toplevel'])).trim()
      const cartella = join(radice, imp.programma)
      if (lockPrima.trim() !== lockDopo.trim() || !existsSync(join(cartella, 'node_modules'))) await run('npm', ['ci', '--no-audit', '--no-fund'], cartella, 30 * 60000)
      const conPacchetto = !!JSON.parse(readFileSync(join(cartella, 'package.json'), 'utf8')).scripts?.pacchetto
      let esito: Esito
      if (conPacchetto && (a.scrivibile ?? scrivibileVera)(win32.dirname(casa))) {
        await run('npm', ['run', 'pacchetto'], cartella, 30 * 60000)
        const da = join(cartella, 'installatore', 'win-unpacked')
        if (!existsSync(join(da, win32.basename(a.eseguibile)))) throw new Error('cartella del programma nuovo non trovata')
        await (a.copia ?? copiaVera)(da, nuovaCasa)
        await (a.lancia ?? lanciaStaccato)(comandoScambio(pid, a.eseguibile, nuovaCasa, registro))
        esito = { stato: 'pronto', da: a.versione, a: nuova, modo: 'cartella', percorso: nuovaCasa }
      } else {
        await run('npm', ['run', 'installatore'], cartella, 30 * 60000)
        const exe = trovaInstallatore(cartella, nuova)
        if (!exe) throw new Error('installatore non trovato')
        await (a.lancia ?? lanciaStaccato)(comandoInstalla(pid, exe, a.eseguibile, registro, false))
        esito = { stato: 'pronto', da: a.versione, a: nuova, modo: 'installatore', percorso: exe }
      }
      pulisciInstallatori(cartella)
      scriviJson(join(a.impostazioni, PRONTO), { versione: nuova, modo: esito.modo, percorso: esito.percorso })
      dice(`versione ${nuova} pronta: si mette alla chiusura`)
      return esito
    } catch (e) {
      falliti[nuova] = ora; scriviJson(join(a.impostazioni, FALLITI), falliti)
      return { stato: 'saltato', nuova, nota: `aggiornamento alla ${nuova} non riuscito: ${(e as Error).message}` }
    }
  } catch (e) {
    return { stato: 'saltato', nota: `niente controllo (rete o sorgente): ${(e as Error).message}` }
  }
}

function leggiPronto (cartella: string): { versione: string; modo: 'cartella' | 'installatore'; percorso: string } | null {
  try { const f = join(cartella, PRONTO); return esiste(f) ? JSON.parse(readFileSync(f, 'utf8')) : null } catch { return null }
}

/**
 * Lo script dello SCAMBIO DELLE CARTELLE: aspetta la chiusura del programma (anche dei processi d'aiuto), porta il
 * disinstallatore nella cartella nuova, poi due spostamenti: la cartella di prima diventa «.vecchia» e la nuova prende
 * il suo posto. Se il primo non riesce (programma riaperto, file in uso) non cambia niente; se il secondo non riesce si
 * rimette la cartella di prima. La «.vecchia» resta fino al prossimo scambio (per tornare indietro a mano).
 */
export function comandoScambio (pid: number, eseguibile: string, nuova: string, registro?: string): string {
  const q = (s: string) => `'${s.replace(/'/g, "''")}'`, casa = win32.dirname(eseguibile), vecchia = casa + '.vecchia'
  return [
    ...(registro ? [`Start-Transcript -Path ${q(registro)} -Append | Out-Null`] : []),
    `Wait-Process -Id ${pid} -ErrorAction SilentlyContinue`,
    `$exe = ${q(eseguibile)}; $fine = (Get-Date).AddSeconds(30)`,
    'while ((Get-Process -ErrorAction SilentlyContinue | Where-Object { $_.Path -eq $exe }) -and (Get-Date) -lt $fine) { Start-Sleep -Milliseconds 500 }',
    'Start-Sleep -Seconds 1',
    `$casa = ${q(casa)}; $nuova = ${q(nuova)}; $vecchia = ${q(vecchia)}`,
    `if (-not (Test-Path -LiteralPath (Join-Path $nuova ${q(win32.basename(eseguibile))}))) { "manca la versione nuova: niente scambio"; exit }`,
    "Get-ChildItem -LiteralPath $casa -Filter 'Uninstall*.exe' -ErrorAction SilentlyContinue | Copy-Item -Destination $nuova -ErrorAction SilentlyContinue",
    'if (Test-Path -LiteralPath $vecchia) { Remove-Item -LiteralPath $vecchia -Recurse -Force -ErrorAction SilentlyContinue }',
    'try { Move-Item -LiteralPath $casa -Destination $vecchia -ErrorAction Stop } catch { "scambio non riuscito (programma in uso?): resta la versione di prima"; exit }',
    'try { Move-Item -LiteralPath $nuova -Destination $casa -ErrorAction Stop; "scambiato: versione nuova al suo posto" } catch { Move-Item -LiteralPath $vecchia -Destination $casa; "scambio non riuscito: rimessa la versione di prima" }',
    ...(registro ? ['Stop-Transcript | Out-Null'] : [])
  ].join('\n')
}

function leggiFalliti (cartella: string): Record<string, number> {
  try { const f = join(cartella, FALLITI); return esiste(f) ? JSON.parse(readFileSync(f, 'utf8')) : {} } catch { return {} }
}

/**
 * Lo script PowerShell che aspetta la chiusura del programma (anche dei suoi processi d'aiuto, stesso eseguibile),
 * installa in silenzio nella stessa cartella e riapre il programma. Scrive tutto in `registro`
 * (aggiornamento.log nelle impostazioni), così si vede a che punto si è fermato.
 */
export function comandoInstalla (pid: number, installatore: string, eseguibile: string, registro?: string, riapri = true): string {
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
    ...(riapri ? [`Start-Process -FilePath ${q(eseguibile)} -WorkingDirectory ${q(win32.dirname(eseguibile))}`, '"riaperto"'] : []),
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
const lanciaStaccato = (script: string) => {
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
  /** facoltativo: per l'avviso «versione pronta» nelle pagine aperte */
  webContents?: { getAllWebContents (): { getURL (): string; executeJavaScript (c: string): Promise<unknown>; isDestroyed (): boolean }[] }
}

/**
 * L'AVVISO DELLA VERSIONE PRONTA (Nico 24/12 aveva provato una correzione che non aveva ancora): un cartellino discreto in
 * basso a destra di ogni pagina del programma, che si chiude con un clic. Solo stili scritti da codice (la regola
 * style-src 'self' delle pagine non li blocca).
 */
export function codiceAvvisoPronta (versione: string, nome: string): string {
  const testo = JSON.stringify(`⬆ ${nome} ${versione} è pronto: si mette quando chiudi il programma`)
  return `(() => { if (document.getElementById('versionePronta')) return
  const d = document.createElement('div'); d.id = 'versionePronta'; d.textContent = ${testo}; d.title = 'Clic per nascondere'
  Object.assign(d.style, { position: 'fixed', right: '12px', bottom: '12px', zIndex: '9999', background: 'rgba(29,32,39,.94)', color: '#e9ecf2', border: '1px solid #d6a64a', borderRadius: '8px', padding: '6px 10px', font: '13px system-ui, sans-serif', cursor: 'pointer', opacity: '.9' })
  d.addEventListener('click', () => d.remove()); document.body.append(d) })()`
}

/** L'avviso dell'aggiornamento BLOCCATO (24/12: un git pull fermo teneva un banco sulla versione vecchia in silenzio):
 *  stesso cartellino, bordo rosso, col perché in breve. */
export function codiceAvvisoBloccato (versione: string, nome: string, nota: string): string {
  const testo = JSON.stringify(`⚠ ${nome} ${versione} è uscito ma non si è potuto preparare: ${nota.slice(0, 220)}`)
  return `(() => { if (document.getElementById('versionePronta')) return
  const d = document.createElement('div'); d.id = 'versionePronta'; d.textContent = ${testo}; d.title = 'Clic per nascondere'
  Object.assign(d.style, { position: 'fixed', right: '12px', bottom: '12px', maxWidth: '46vw', zIndex: '9999', background: 'rgba(60,24,28,.95)', color: '#f2e6e6', border: '1px solid #c0455a', borderRadius: '8px', padding: '6px 10px', font: '13px system-ui, sans-serif', cursor: 'pointer' })
  d.addEventListener('click', () => d.remove()); document.body.append(d) })()`
}

/** Quanto aspetta dopo l'apertura prima di guardare (il programma intanto finisce di caricare i modelli). */
export const ATTESA_SOTTOFONDO_MS = 45_000

/**
 * Da chiamare in app.whenReady(): risponde subito false (si apre la finestra normale, sempre) e, poco dopo, prepara la
 * versione nuova in sottofondo; la versione nuova si mette da sola quando il programma si chiude. Con un'altra copia
 * del programma già aperta non si fa niente. `--senza-aggiornare` fra gli argomenti salta il controllo. Nome, colore e
 * icona restano per compatibilità con i banchi che la chiamano (non c'è più la finestra d'attesa).
 */
export async function avvioConAggiornamento (e: PezziElectron, nome: string, _colore?: string, _icona?: string): Promise<boolean> {
  if (process.argv.includes('--senza-aggiornare') || !e.app.requestSingleInstanceLock()) return false
  const t = setTimeout(() => {
    void preparaInSottofondo({ versione: e.app.getVersion(), impostazioni: e.app.getPath('userData'), eseguibile: process.execPath, installato: e.app.isPackaged, avvisa: (x) => console.log(`[aggiornamento] ${nome}: ${x}`) })
      .then((esito) => {
        console.log(`[aggiornamento] ${esito.stato === 'pronto' ? `${esito.da} → ${esito.a} alla chiusura (${esito.modo})` : esito.nota}`)
        if (!e.webContents) return
        const codice = esito.stato === 'pronto' ? codiceAvvisoPronta(esito.a, nome) : esito.nuova ? codiceAvvisoBloccato(esito.nuova, nome, esito.nota) : ''
        if (!codice) return
        for (const w of e.webContents.getAllWebContents()) if (!w.isDestroyed() && /\/pagina\//.test(w.getURL())) void w.executeJavaScript(codice).catch(() => {})
      }, () => {})
  }, ATTESA_SOTTOFONDO_MS)
  t.unref?.()
  return false
}
