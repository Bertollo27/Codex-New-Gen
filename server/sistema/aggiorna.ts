// «Aggiorna NG» dalle Impostazioni del sigillo (Nico 15/12/2026), ripreso ripulito da server/sistema/aggiorna.ts del
// Codex di prima. Fa quello che fa l'icona del desktop (strumenti/avvio/avvia.ps1): scarica le novità del ramo seguito,
// prepara dipendenze e interfaccia, e riavvia il server SOLO se è cambiato qualcosa che il server usa. Se la
// preparazione fallisce torna alla versione di prima e il server acceso resta quello: l'errore si vede nel programma.
// Dopo l'aggiornamento scrive in dati/aggiornamento.json cosa è cambiato: la pagina, ricaricata, lo mostra una volta.
import { execFile, spawn } from 'node:child_process'
import { promisify } from 'node:util'
import { dirname, join } from 'node:path'
import { existsSync, readFileSync, writeFileSync, mkdirSync, rmSync } from 'node:fs'
import { createHash } from 'node:crypto'
import { fileURLToPath } from 'node:url'
import { Errore } from '../azioni/catalogo.ts'

const esegui = promisify(execFile)
export const RADICE = join(dirname(fileURLToPath(import.meta.url)), '..', '..') // la cartella del programma
const git = async (...a: string[]) => (await esegui('git', a, { cwd: RADICE, maxBuffer: 8 << 20, env: { ...process.env, GIT_TERMINAL_PROMPT: '0' } })).stdout.trim()
const npm = (a: string[]) => esegui(process.platform === 'win32' ? 'npm.cmd' : 'npm', a, { cwd: RADICE, shell: true, timeout: 10 * 60_000, maxBuffer: 32 << 20 })

export interface Novita { ramo: string; versione: string; nuovi: { id: string; titolo: string }[]; errore: string | null }
export interface Aggiornamento { quando: string; da: string; a: string; nuovi: string[]; riavvio: boolean }

let inCorso = false

/** Il server va riavviato solo se cambia qualcosa che usa: tutto, tranne interfaccia (si ricostruisce e basta),
 *  documenti, prove e specifiche. Le dipendenze nuove (package-lock) chiedono sempre il riavvio. */
export function serveRiavvio(cambiati: string[]): boolean {
  return cambiati.some((f) => !/^(client|docs|specs|test)\//.test(f) && !/\.md$/i.test(f))
}
/** L'interfaccia va ricostruita se cambia lei, il codice condiviso o le dipendenze. */
export const serveCostruire = (cambiati: string[]) => cambiati.some((f) => /^(client|condiviso)\//.test(f) || /^package(-lock)?\.json$/.test(f))

/** La stessa firma dell'icona (commit|SHA256 del package-lock in maiuscolo): così l'icona non rifà la preparazione. */
export function firma(commit: string) {
  return `${commit}|${createHash('sha256').update(readFileSync(join(RADICE, 'package-lock.json'))).digest('hex').toUpperCase()}`
}

/** La versione installata, senza andare in rete. */
export async function novitaLocale() {
  return { versione: await git('rev-parse', '--short', 'HEAD').catch(() => '') }
}

/** Le novità sul ramo seguito, senza cambiare niente. */
export async function novita(): Promise<Novita> {
  const ramo = await git('rev-parse', '--abbrev-ref', 'HEAD').catch(() => '')
  const versione = await git('rev-parse', '--short', 'HEAD').catch(() => '')
  if (!ramo || ramo === 'HEAD') return { ramo, versione, nuovi: [], errore: 'Il programma non segue un ramo: aggiornalo dall\'icona sul desktop.' }
  try { await esegui('git', ['fetch', 'origin', ramo], { cwd: RADICE, env: { ...process.env, GIT_TERMINAL_PROMPT: '0' }, timeout: 60_000 }) }
  catch { return { ramo, versione, nuovi: [], errore: 'Non riesco a scaricare le novità (rete?).' } }
  const log = await git('log', '--format=%h%x09%s', `HEAD..origin/${ramo}`).catch(() => '')
  return { ramo, versione, nuovi: log ? log.split('\n').map((r) => { const [id, ...t] = r.split('\t'); return { id, titolo: t.join('\t') } }) : [], errore: null }
}

/** Scarica e prepara. Risponde quando il codice nuovo è pronto, dicendo se il server va riavviato. */
export async function prepara(dati: string): Promise<Aggiornamento> {
  if (process.platform !== 'win32' && !process.env.NG_AGGIORNA) throw new Errore('L\'aggiornamento dal programma c\'è solo sul PC Windows.')
  if (inCorso) throw new Errore('Un aggiornamento è già in corso.')
  inCorso = true
  try {
    const n = await novita()
    if (n.errore) throw new Errore(n.errore)
    const da = await git('rev-parse', 'HEAD')
    if (!n.nuovi.length) return { quando: new Date().toISOString(), da, a: da, nuovi: [], riavvio: false }
    await git('reset', '--hard', `origin/${n.ramo}`)
    const a = await git('rev-parse', 'HEAD')
    const cambiati = (await git('diff', '--name-only', da, a)).split('\n').filter(Boolean)
    try {
      if (cambiati.includes('package-lock.json') || !existsSync(join(RADICE, 'node_modules'))) await npm(['install', '--no-audit', '--no-fund', '--loglevel=error'])
      if (serveCostruire(cambiati) || !existsSync(join(RADICE, 'client', 'dist', 'index.html'))) await npm(['run', 'build', '--silent'])
    } catch (e) {
      // si torna alla versione di prima (e alla sua interfaccia): il server acceso resta quello vecchio
      await git('reset', '--hard', da).catch(() => {})
      await npm(['run', 'build', '--silent']).catch(() => {})
      const x = e as { stderr?: string; stdout?: string; message?: string }
      throw new Errore(`La preparazione non è riuscita, resta la versione di prima.\n${String(x.stderr || x.stdout || x.message || e).trim().split('\n').slice(-8).join('\n')}`)
    }
    mkdirSync(dati, { recursive: true })
    writeFileSync(join(dati, '.preparato'), firma(a))
    const fatto: Aggiornamento = { quando: new Date().toISOString(), da, a, nuovi: n.nuovi.map((c) => c.titolo), riavvio: serveRiavvio(cambiati) }
    writeFileSync(join(dati, 'aggiornamento.json'), JSON.stringify(fatto, null, 1))
    return fatto
  } finally { inCorso = false }
}

/** Cosa è cambiato con l'ultimo aggiornamento, finché la pagina non l'ha mostrato. */
export function daMostrare(dati: string): Aggiornamento | null {
  try { return JSON.parse(readFileSync(join(dati, 'aggiornamento.json'), 'utf8')) as Aggiornamento } catch { return null }
}
export function mostrato(dati: string) { rmSync(join(dati, 'aggiornamento.json'), { force: true }) }

/** Riavvio sempre automatico: un processo node staccato (riparti.ts) aspetta che questo server si chiuda e accende
 *  quello nuovo senza finestra. Su Windows passa da «cmd /c start» (lezione del Codex di prima: un figlio staccato
 *  lanciato direttamente da node a volte moriva col padre); altrove spawn staccato. Prima di uscire si chiude la
 *  sessione del tavolo (chiudi), come allo spegnimento normale. */
export function riavvia(dati: string, porta: number, chiudi: () => Promise<unknown>) {
  const argomenti = ['--no-warnings', join('server', 'sistema', 'riparti.ts'), String(process.pid), String(porta), dati]
  const p = process.platform === 'win32'
    ? spawn('cmd.exe', ['/c', 'start', '""', '/b', `"${process.execPath}"`, ...argomenti.map((x) => `"${x}"`)], { cwd: RADICE, detached: true, stdio: 'ignore', windowsHide: true, windowsVerbatimArguments: true })
    : spawn(process.execPath, argomenti, { cwd: RADICE, detached: true, stdio: 'ignore' })
  p.unref()
  setTimeout(() => { void chiudi().catch(() => {}).finally(() => process.exit(0)) }, 1200).unref()
}
