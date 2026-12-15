// Il riavvio del server dopo «Aggiorna NG», ripreso ripulito da server/sistema/riparti.ts del Codex di prima.
//   node server/sistema/riparti.ts <pid del server vecchio> <porta> <cartella dei dati>
// Aspetta che il server vecchio si chiuda (dopo 30 secondi lo chiude lui), accende quello nuovo staccato e senza
// finestra, aspetta che risponda e scrive dati/.avviato (la firma che legge l'icona). Il diario va in dati/riavvio.log.
import { spawn, execFileSync } from 'node:child_process'
import { appendFileSync, mkdirSync, openSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { RADICE, firma } from './aggiorna.ts'

const [pidVecchio, portaTesto, datiArg] = process.argv.slice(2)
const porta = Number(portaTesto) || 4500
const dati = datiArg || join(RADICE, 'dati')
mkdirSync(dati, { recursive: true })
const log = (t: string) => { try { appendFileSync(join(dati, 'riavvio.log'), `${new Date().toISOString()} ${t}\n`) } catch { /* niente */ } }
const vivo = (pid: number) => { try { process.kill(pid, 0); return true } catch { return false } }
const aspetta = (ms: number) => new Promise((r) => setTimeout(r, ms))
const risponde = async () => { try { return (await fetch(`http://127.0.0.1:${porta}/api/catalogo`, { signal: AbortSignal.timeout(2000) })).ok } catch { return false } }

async function main() {
  const pid = Number(pidVecchio)
  log(`riavvio: aspetto il server vecchio (${pid || '?'}) sulla porta ${porta}`)
  for (let i = 0; i < 60 && pid && vivo(pid); i++) await aspetta(500)
  if (pid && vivo(pid)) { log('il server vecchio non si chiude: lo chiudo io'); try { process.kill(pid) } catch { /* già chiuso */ } await aspetta(1500) }
  for (let i = 0; i < 20 && await risponde(); i++) await aspetta(500)
  const uscita = openSync(join(dati, 'server.log'), 'a')
  const server = spawn(process.execPath, ['--no-warnings', join('server', 'avvio.ts')], { cwd: RADICE, detached: true, windowsHide: true, stdio: ['ignore', uscita, uscita], env: { ...process.env, CODEX_DATI: dati, PORTA: String(porta) } })
  server.unref()
  log(`acceso il server nuovo (${server.pid})`)
  for (let i = 0; i < 120; i++) {
    await aspetta(500)
    if (await risponde()) {
      try { writeFileSync(join(dati, '.avviato'), firma(execFileSync('git', ['rev-parse', 'HEAD'], { cwd: RADICE }).toString().trim())) } catch { /* senza git: niente firma */ }
      log('il server nuovo risponde')
      return
    }
  }
  log('il server nuovo non risponde dopo 60 secondi: guarda dati/server.log')
}
main().catch((e) => log(`errore: ${(e as Error)?.message ?? e}`)).finally(() => process.exit(0))
