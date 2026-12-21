// IL PROTOCOLLO banco://app/…: la finestra e l'officina leggono i loro file (pagine, wasm, modello delle pose) solo
// da dist/, con il tipo giusto. Niente file:// (fetch e wasm non lo amano) e niente fuori da dist/.
import { protocol } from 'electron'
import { readFile } from 'node:fs/promises'
import { extname, join, normalize, sep } from 'node:path'

const TIPI: Record<string, string> = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.wasm': 'application/wasm', '.json': 'application/json', '.map': 'application/json', '.task': 'application/octet-stream', '.png': 'image/png' }

/** Da chiamare prima che l'app sia pronta. */
export function registraSchema () {
  protocol.registerSchemesAsPrivileged([{ scheme: 'banco', privileges: { standard: true, secure: true, supportFetchAPI: true, corsEnabled: true } }])
}

/** Da chiamare ad app pronta: serve i file di «radice» (la cartella dist). */
export function servi (radice: string) {
  protocol.handle('banco', async (req) => {
    const u = new URL(req.url), p = normalize(join(radice, decodeURIComponent(u.pathname)))
    if (u.host !== 'app' || !p.startsWith(radice + sep)) return new Response('vietato', { status: 403 })
    try { return new Response(await readFile(p), { headers: { 'content-type': TIPI[extname(p)] ?? 'application/octet-stream' } }) } catch { return new Response('non trovato', { status: 404 }) }
  })
}
