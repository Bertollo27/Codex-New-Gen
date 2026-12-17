// L'avvio del programma: un server HTTP con UNA porta per le azioni vere (POST /api/azione), il loro catalogo
// (GET /api/catalogo), il BANCO delle simulazioni (/api/banco/<chiave>) e l'interfaccia già costruita (client/dist).
// Dati in CODEX_DATI (di base ./dati).
// Il banco è l'attrezzo del metodo: tiene su file (dati/banco/<chiave>.json) quello che le simulazioni salvano,
// così resta fra un avvio e l'altro e Claude lo legge (le note di Nico sono in dati/banco/note.json). Non calcola niente.

import { createServer, type IncomingMessage } from 'node:http'
import { readFileSync, writeFileSync, existsSync, statSync, mkdirSync, renameSync, createReadStream } from 'node:fs'
import { join, extname, resolve } from 'node:path'
import { catalogo, eseguiDa, Errore, type Contesto } from './azioni/indice.ts'
import { codiceDi } from '../condiviso/errori.ts'
import { termina } from './accoglienza/porta.ts'
import { connessioni } from './centralino/centralino.ts'
import { fileDaServire, AUDIO } from './centralino/librerie.ts'
import { FORMATI } from './centralino/spartiti.ts'
import { librerie, leggi } from './librerie/anagrafe.ts'
import { fileAsset } from './librerie/spartiti.ts'
import { fileVoce } from './librerie/ingresso-audio.ts'
import type { Risposta } from '../condiviso/tipi.ts'


const DATI = resolve(process.env.CODEX_DATI ?? 'dati')
const BANCO = join(DATI, 'banco')
const PORTA = Number(process.env.PORTA ?? 4500)
const PAGINA = resolve('client/dist')
const ctx: Contesto = { dati: DATI }
const TIPI: Record<string, string> = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.css': 'text/css', '.svg': 'image/svg+xml', '.png': 'image/png', '.webp': 'image/webp', '.json': 'application/json' }
mkdirSync(BANCO, { recursive: true })

const corpo = (req: IncomingMessage) => new Promise<string>((ok, no) => {
  let c = ''
  req.on('data', (x) => { c += x; if (c.length > 5e6) { req.destroy(); no(new Errore('Troppi dati')) } })
  req.on('end', () => ok(c))
})

const server = createServer(async (req, res) => {
  const url = new URL(req.url ?? '/', 'http://x')
  const json = (code: number, x: unknown) => { res.writeHead(code, { 'content-type': 'application/json; charset=utf-8' }); res.end(JSON.stringify(x)) }
  try {
    if (url.pathname === '/api/catalogo' && req.method === 'GET') return json(200, catalogo())
    if (url.pathname === '/api/azione' && req.method === 'POST') {
      const r = JSON.parse(await corpo(req) || '{}') as { nome?: unknown; dati?: unknown; dove?: unknown }
      return json(200, { ok: true, esito: await eseguiDa(ctx, String(r.nome ?? ''), r.dati, r.dove) } satisfies Risposta)
    }
    // l'ascolto dei campioni delle librerie scaricate: solo file audio dentro la cartella della connessione accesa
    if (url.pathname === '/api/libreria' && req.method === 'GET') {
      const c = connessioni(ctx).find((x) => x.servizio === 'librerie' && x.accesa && x.indirizzo)
      const f = c ? fileDaServire(c.indirizzo!, url.searchParams.get('f') ?? '') : null
      if (!f) { res.writeHead(404); res.end(); return }
      res.writeHead(200, { 'content-type': AUDIO[extname(f).toLowerCase()], 'content-length': statSync(f).size, 'cache-control': 'max-age=86400' })
      createReadStream(f).pipe(res); return
    }
    // l'ascolto di un audio dell'Ingresso audio, prima che Nico decida
    if (url.pathname === '/api/ingresso' && req.method === 'GET') {
      const f = fileVoce(DATI, url.searchParams.get('id') ?? '')
      if (!f || !AUDIO[extname(f).toLowerCase()]) { res.writeHead(404); res.end(); return }
      res.writeHead(200, { 'content-type': AUDIO[extname(f).toLowerCase()], 'content-length': statSync(f).size })
      createReadStream(f).pipe(res); return
    }
    // il file di uno spartito archiviato, da scaricare o aprire con un programma di musica
    if (url.pathname === '/api/asset' && req.method === 'GET') {
      const x = leggi(librerie(DATI), url.searchParams.get('c') ?? ''), f = ['spartiti', 'effetti-sonori', 'brani', 'campioni'].includes(x.libreria) ? fileAsset(DATI, x) : null
      if (!f) { res.writeHead(404); res.end(); return }
      res.writeHead(200, { 'content-type': FORMATI[extname(f).toLowerCase()]?.tipo ?? AUDIO[extname(f).toLowerCase()] ?? 'application/octet-stream', 'content-length': statSync(f).size, 'content-disposition': `attachment; filename="${x.nome}.${x.estensione}"` })
      createReadStream(f).pipe(res); return
    }
    const b = /^\/api\/banco\/([a-z0-9-]{1,60})$/.exec(url.pathname)
    if (b) {
      const f = join(BANCO, `${b[1]}.json`)
      if (req.method === 'GET') return json(200, existsSync(f) ? JSON.parse(readFileSync(f, 'utf8')) : null)
      if (req.method === 'PUT') {
        const valore = JSON.parse(await corpo(req))
        writeFileSync(f + '.tmp', JSON.stringify(valore, null, 1)); renameSync(f + '.tmp', f)
        return json(200, true)
      }
    }
  } catch (e) {
    return json(e instanceof Errore ? 400 : 500, { ok: false, errore: (e as Error).message, codice: codiceDi(e) } satisfies Risposta)
  }
  // l'interfaccia costruita: ogni percorso che non è un file torna alla pagina
  let f = join(PAGINA, decodeURIComponent(url.pathname))
  if (!f.startsWith(PAGINA) || !existsSync(f) || statSync(f).isDirectory()) f = join(PAGINA, 'index.html')
  if (!existsSync(f)) { res.writeHead(503); res.end('Interfaccia non costruita: npm run build'); return }
  res.writeHead(200, { 'content-type': TIPI[extname(f)] ?? 'application/octet-stream' })
  res.end(readFileSync(f))
})

server.listen(PORTA, '127.0.0.1', () => {
  console.log(`Codex New Gen su http://127.0.0.1:${PORTA} (dati in ${DATI})`)
  // il numero del processo, per l'icona del desktop che deve riavviarlo (strumenti/avvio/avvia.ps1)
  writeFileSync(join(DATI, '.server-pid'), String(process.pid))
})

// allo spegnimento la sessione si chiude: il tunnel non resta aperto su internet
for (const segnale of ['SIGINT', 'SIGTERM', 'SIGHUP'] as const) process.once(segnale, () => { void termina(ctx).finally(() => process.exit(0)) })
