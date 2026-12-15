// Il server del MODULO MONDO 3D, separato da quello di NG (Nico 15/12/2026): porta 4510, le sue azioni (POST
// /api/azione), il suo catalogo (GET /api/catalogo) e la sua pagina (moduli/mondo-3d/client/dist).
// Dati nella stessa cartella di NG (CODEX_DATI, di base ./dati), sotto mondo-3d/.
// Si lancia dalla radice del repository: node --no-warnings moduli/mondo-3d/server/avvio.ts

import { createServer, type IncomingMessage } from 'node:http'
import { existsSync, readFileSync, statSync } from 'node:fs'
import { extname, join, resolve, sep } from 'node:path'
import { catalogo, esegui, Errore, type Contesto } from './azioni.ts'
import { fileCottura } from './cottura.ts'
import { fileCampione } from './materiali.ts'

const DATI = resolve(process.env.CODEX_DATI ?? 'dati')
const PORTA = Number(process.env.PORTA_MONDO3D ?? 4510)
const PAGINA = resolve(import.meta.dirname, '..', 'client', 'dist')
const ctx: Contesto = { dati: DATI }
const TIPI: Record<string, string> = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.css': 'text/css', '.svg': 'image/svg+xml', '.png': 'image/png', '.json': 'application/json' }

const corpo = (req: IncomingMessage) => new Promise<string>((ok, no) => {
  let c = ''
  req.on('data', (x) => { c += x; if (c.length > 5e6) { req.destroy(); no(new Errore('Troppi dati')) } })
  req.on('end', () => ok(c))
})

createServer(async (req, res) => {
  const url = new URL(req.url ?? '/', 'http://x')
  const json = (code: number, x: unknown) => { res.writeHead(code, { 'content-type': 'application/json; charset=utf-8' }); res.end(JSON.stringify(x)) }
  try {
    if (url.pathname === '/api/catalogo' && req.method === 'GET') return json(200, catalogo())
    if (url.pathname === '/api/azione' && req.method === 'POST') {
      const r = JSON.parse(await corpo(req) || '{}') as { nome?: unknown; dati?: unknown }
      return json(200, { ok: true, esito: await esegui(ctx, String(r.nome ?? ''), r.dati) })
    }
    if (req.method !== 'GET') return json(405, { ok: false, errore: 'Metodo non ammesso' })
    // le immagini dell'ultima cottura: /cotture/<progetto>/<file>
    const c = /^\/cotture\/([^/]+)\/([^/]+)$/.exec(url.pathname)
    if (c) {
      const f = fileCottura(ctx, c[1], c[2])
      if (!f) return json(404, { ok: false, errore: 'Cottura non trovata' })
      res.writeHead(200, { 'content-type': TIPI[extname(f)] ?? 'application/octet-stream', 'cache-control': 'no-cache' })
      return res.end(readFileSync(f))
    }
    // i campioni dei materiali: /campioni/<ms-XXXX>/<file>
    const m = /^\/campioni\/([^/]+)\/([^/]+)$/.exec(url.pathname)
    if (m) {
      const f = fileCampione(ctx, m[1], m[2])
      if (!f) return json(404, { ok: false, errore: 'Campione non trovato' })
      res.writeHead(200, { 'content-type': 'image/png', 'cache-control': 'no-cache' })
      return res.end(readFileSync(f))
    }
    // la pagina: un file dentro client/dist, altrimenti index.html
    let f = resolve(PAGINA, '.' + decodeURIComponent(url.pathname))
    if (!f.startsWith(PAGINA + sep) || !existsSync(f) || statSync(f).isDirectory()) f = join(PAGINA, 'index.html')
    if (!existsSync(f)) { res.writeHead(503, { 'content-type': 'text/plain; charset=utf-8' }); res.end('La pagina del modulo non è costruita: npm run build:3d'); return }
    res.writeHead(200, { 'content-type': TIPI[extname(f)] ?? 'application/octet-stream' })
    res.end(readFileSync(f))
  } catch (e) {
    json(200, { ok: false, errore: e instanceof Errore ? e.message : `Errore del modulo: ${(e as Error).message}` })
    if (!(e instanceof Errore)) console.error(e)
  }
}).listen(PORTA, '127.0.0.1', () => console.log(`Mondo 3D su http://127.0.0.1:${PORTA}`))
