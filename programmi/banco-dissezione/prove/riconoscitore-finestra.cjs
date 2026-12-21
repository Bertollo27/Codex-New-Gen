// Prova di pelle e vestito nella finestra vera (specifica 009), con un riconoscitore finto in questo processo:
// node prove/riconoscitore-finestra.cjs <programma> <modello> <cartella dati>
// Il finto controlla le foto (lato, numeri di faccia entro i triangoli, fondo bianco dove non c'è nessun triangolo) e
// risponde «pelle» sopra la metà della foto di fronte e «vestito» sotto: così si vede se i numeri cadono al posto giusto.
const { _electron } = require('playwright')
const http = require('node:http'), fs = require('node:fs'), path = require('node:path'), zlib = require('node:zlib')

/** PNG RGBA 8 bit senza interlacciamento (quelli dell'officina) → pixel. */
function leggiPng (b) {
  let o = 8, w = 0, h = 0, ct = 0; const dati = []
  while (o < b.length) { const n = b.readUInt32BE(o), t = b.toString('ascii', o + 4, o + 8), d = b.subarray(o + 8, o + 8 + n); if (t === 'IHDR') { w = d.readUInt32BE(0); h = d.readUInt32BE(4); ct = d[9] } if (t === 'IDAT') dati.push(d); o += 12 + n }
  const bpp = ct === 6 ? 4 : 3, r = zlib.inflateSync(Buffer.concat(dati)), out = Buffer.alloc(w * h * bpp), riga = w * bpp
  for (let y = 0; y < h; y++) { const f = r[y * (riga + 1)], s = r.subarray(y * (riga + 1) + 1, (y + 1) * (riga + 1))
    for (let x = 0; x < riga; x++) { const a = x >= bpp ? out[y * riga + x - bpp] : 0, u = y ? out[(y - 1) * riga + x] : 0, c = x >= bpp && y ? out[(y - 1) * riga + x - bpp] : 0
      const p = a + u - c, pa = Math.abs(p - a), pb = Math.abs(p - u), pc = Math.abs(p - c)
      out[y * riga + x] = (s[x] + [0, a, u, (a + u) >> 1, pa <= pb && pa <= pc ? a : pb <= pc ? u : c][f]) & 255 } }
  return { w, h, bpp, px: out }
}

;(async () => {
  const [dir, file, dati] = process.argv.slice(2)
  const esame = {}
  const server = http.createServer((req, res) => { let corpo = ''; req.on('data', (c) => { corpo += c }); req.on('end', () => {
    try {
      const { cartella } = JSON.parse(corpo), info = JSON.parse(fs.readFileSync(path.join(cartella, 'info.json'), 'utf8')), L = info.LATO, nf = info.nfacce
      const lab = new Uint8Array(nf), viste = []
      for (const a of info.angoli) {
        const id = new Uint32Array(fs.readFileSync(path.join(cartella, `id_${a}.bin`)).buffer.slice(0)), col = leggiPng(fs.readFileSync(path.join(cartella, `col_${a}.png`)))
        let max = 0, pieni = 0, accordo = 0; const visti = new Set()
        for (let i = 0; i < id.length; i++) { const v = id[i]; if (v > max) max = v; if (v) { pieni++; visti.add(v) }
          const bianco = col.px[i * col.bpp] > 250 && col.px[i * col.bpp + 1] > 250 && col.px[i * col.bpp + 2] > 250; if (bianco === !v) accordo++
          if (a === 0 && v) { const y = Math.floor(i / L); if (!lab[v - 1]) lab[v - 1] = y < L / 2 ? 2 : 3 } }
        viste.push({ a, lato: col.w, max, pieni, triangoli: visti.size, accordo: +(accordo / id.length).toFixed(4) })
      }
      const facce = new Uint32Array(fs.readFileSync(path.join(cartella, 'facce.bin')).buffer.slice(0))
      Object.assign(esame, { L, nf, viste, facce: facce.length, maxFaccia: facce.reduce((m, x) => Math.max(m, x), 0), visti: lab.reduce((n, x) => n + (x ? 1 : 0), 0) })
      fs.writeFileSync(info.banco, JSON.stringify({ formato: 'banco-analisi/1', chiave: info.chiave, zone: { formato: 'zone/1', lab: Buffer.from(lab).toString('base64'), facce: nf, programma: { codice: 'PRG-0009', versione: 'finto' }, impronta: 'prova', conta: {} } }))
      res.writeHead(200).end('{}')
    } catch (e) { esame.errore = String(e); res.writeHead(500).end('{}') }
  }) })
  await new Promise((ok) => server.listen(0, '127.0.0.1', ok))
  const app = await _electron.launch({ executablePath: dir + '/node_modules/electron/dist/electron', args: ['.', '--no-sandbox', '--use-angle=swiftshader'], cwd: dir, env: { ...process.env, BANCO_DATI: dati, BANCO_RICONOSCITORE: `http://127.0.0.1:${server.address().port}` } })
  const err = [], info = []
  const w = await require('./pagina.cjs')(app); w.on('console', m => { if (m.type() === 'error') err.push(m.text().slice(0, 200)); if (m.type() === 'info') info.push(m.text()) }); w.on('pageerror', e => err.push('pageerror ' + e.message))
  await w.waitForLoadState('domcontentloaded')
  // le voci a scomparsa dell'interfaccia (specifiche 019-020) aperte: le prove cliccano i loro pulsanti
  await w.evaluate(() => document.querySelectorAll('#destra details, #sinistra details').forEach((d) => { d.open = true }))
  await app.evaluate(({ dialog }, f) => { dialog.showOpenDialog = async () => ({ canceled: false, filePaths: [f] }) }, file)
  const out = {}
  let t0 = Date.now(); await w.click('#bApri')
  await w.waitForFunction(() => /riconoscitore lavora/.test(document.getElementById('statoRic').textContent) || /BD-/.test(document.getElementById('avviso').textContent), null, { timeout: 600000 })
  out.foto = Date.now() - t0; out.stato = await w.textContent('#statoRic')
  await w.waitForFunction(() => [...document.querySelectorAll('#zone li input')].some((x) => /riconoscitore/.test(x.value)) || /BD-/.test(document.getElementById('avviso').textContent), null, { timeout: 120000 })
  out.fatto = Date.now() - t0; out.avviso = await w.textContent('#avviso')
  out.zone = await w.$$eval('#zone li', l => l.map(x => x.querySelector('input').value + ' ' + (x.querySelector('small')?.textContent ?? '')))
  out.catena = (await w.textContent('#catena')).slice(0, 200)
  await w.waitForTimeout(1500); await w.screenshot({ path: dati + '-zone.png' })
  // riaprendo, le zone non si mettono una seconda volta
  await w.evaluate(() => document.querySelector('#elenco li').click()); await w.waitForTimeout(4000)
  out.zoneRiaperte = await w.$$eval('#zone li input', l => l.map(x => x.value))
  out.esame = esame; out.info = info.filter((t) => /Colore/.test(t)); out.err = err
  console.log(JSON.stringify(out, null, 1)); await app.close(); server.close()
})().catch(e => { console.error(e); process.exit(1) })
