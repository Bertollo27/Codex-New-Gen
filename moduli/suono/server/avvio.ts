// Il server del MODULO SUONO, separato da quello di NG come il Mondo 3D: porta 4520, le sue azioni (POST /api/azione),
// il suo catalogo (GET /api/catalogo), la libreria degli strumenti (GET /libreria/<strumento>/<file>) e la sua pagina
// (moduli/suono/client/dist). Dati nella cartella di NG (CODEX_DATI, di base ./dati); libreria in SUONO_LIBRERIA,
// altrimenti <dati>/suono/libreria-sfz. Si lancia dalla radice: node --no-warnings moduli/suono/server/avvio.ts
import { createServer, type IncomingMessage } from 'node:http'
import { existsSync, readFileSync, statSync, createReadStream } from 'node:fs'
import { extname, join, resolve, sep } from 'node:path'
import { catalogo, esegui, Errore, type Contesto } from './azioni.ts'
import { fileLibreria } from './vivo.ts'

const DATI = resolve(process.env.CODEX_DATI ?? 'dati')
const PORTA = Number(process.env.PORTA_SUONO ?? 4520)
const PAGINA = resolve(import.meta.dirname, '..', 'client', 'dist')
const ctx: Contesto = { dati: DATI }
const TIPI: Record<string, string> = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.css': 'text/css', '.svg': 'image/svg+xml', '.png': 'image/png', '.json': 'application/json', '.flac': 'audio/flac', '.sfz': 'text/plain; charset=utf-8' }

const corpo = (req: IncomingMessage) => new Promise<string>((ok, no) => {
  let c = ''
  req.on('data', (x) => { c += x; if (c.length > 1e6) { req.destroy(); no(new Errore('Troppi dati')) } })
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
    if (url.pathname.startsWith('/libreria/')) {
      const f = fileLibreria(ctx, decodeURIComponent(url.pathname.slice('/libreria/'.length)))
      if (!f) return json(404, { ok: false, errore: 'File della libreria non trovato' })
      // i campioni non cambiano spesso: la pagina li tiene in cache per un giorno
      res.writeHead(200, { 'content-type': TIPI[extname(f)] ?? 'application/octet-stream', 'cache-control': 'max-age=86400' })
      return createReadStream(f).pipe(res)
    }
    let f = resolve(PAGINA, '.' + decodeURIComponent(url.pathname))
    if (!f.startsWith(PAGINA + sep) || !existsSync(f) || statSync(f).isDirectory()) f = join(PAGINA, 'index.html')
    if (!existsSync(f)) { res.writeHead(503, { 'content-type': 'text/plain; charset=utf-8' }); res.end('La pagina del modulo non è costruita: npm run build:suono'); return }
    res.writeHead(200, { 'content-type': TIPI[extname(f)] ?? 'application/octet-stream' })
    res.end(readFileSync(f))
  } catch (e) {
    json(200, { ok: false, errore: e instanceof Errore ? e.message : `Errore del modulo: ${(e as Error).message}` })
    if (!(e instanceof Errore)) console.error(e)
  }
}).listen(PORTA, '127.0.0.1', () => console.log(`Suono su http://127.0.0.1:${PORTA}`))
