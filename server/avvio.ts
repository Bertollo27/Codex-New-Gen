// L'avvio del programma: un server HTTP con UNA porta per le azioni (POST /api/azione), il catalogo
// (GET /api/catalogo) e l'interfaccia già costruita (client/dist). Dati in CODEX_DATI (di base ./dati).

import { createServer } from 'node:http'
import { readFileSync, existsSync, statSync } from 'node:fs'
import { join, extname, resolve } from 'node:path'
import { apriDatabase } from './db/database.ts'
import { catalogo, esegui, Errore, type Contesto } from './azioni/catalogo.ts'
import './azioni/navigazione.ts'
import './azioni/plasma.ts'
import './azioni/francobolli.ts'
import type { Risposta } from '../condiviso/tipi.ts'

const DATI = resolve(process.env.CODEX_DATI ?? 'dati')
const PORTA = Number(process.env.PORTA ?? 4500)
const PAGINA = resolve('client/dist')
const ctx: Contesto = { db: apriDatabase(join(DATI, 'codex.db')), dati: DATI }
const TIPI: Record<string, string> = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.css': 'text/css', '.svg': 'image/svg+xml', '.png': 'image/png', '.webp': 'image/webp', '.json': 'application/json' }

const server = createServer((req, res) => {
  const url = new URL(req.url ?? '/', 'http://x')
  const json = (code: number, x: unknown) => { res.writeHead(code, { 'content-type': 'application/json; charset=utf-8' }); res.end(JSON.stringify(x)) }
  if (url.pathname === '/api/catalogo' && req.method === 'GET') return json(200, catalogo())
  if (url.pathname === '/api/azione' && req.method === 'POST') {
    let corpo = ''
    req.on('data', (c) => { corpo += c; if (corpo.length > 5e6) req.destroy() })
    req.on('end', () => {
      try {
        const r = JSON.parse(corpo || '{}') as { nome?: unknown; dati?: unknown }
        json(200, { ok: true, esito: esegui(ctx, String(r.nome ?? ''), r.dati) } satisfies Risposta)
      } catch (e) {
        json(e instanceof Errore ? 400 : 500, { ok: false, errore: (e as Error).message } satisfies Risposta)
      }
    })
    return
  }
  // l'interfaccia costruita: ogni percorso che non è un file torna alla pagina
  let f = join(PAGINA, decodeURIComponent(url.pathname))
  if (!f.startsWith(PAGINA) || !existsSync(f) || statSync(f).isDirectory()) f = join(PAGINA, 'index.html')
  if (!existsSync(f)) { res.writeHead(503); res.end('Interfaccia non costruita: npm run build'); return }
  res.writeHead(200, { 'content-type': TIPI[extname(f)] ?? 'application/octet-stream' })
  res.end(readFileSync(f))
})

server.listen(PORTA, '127.0.0.1', () => console.log(`Codex New Gen su http://127.0.0.1:${PORTA} (dati in ${DATI})`))
