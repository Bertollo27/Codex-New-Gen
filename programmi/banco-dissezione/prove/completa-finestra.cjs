// Prova di «🧠 Completa» nella finestra vera (specifica 010), con un riconoscitore finto in questo processo:
// node prove/completa-finestra.cjs <programma> <modello> <cartella dati>
// Il finto risponde alle zone (tutto «vestito») e a Completa: copertura 90% per i triangoli che nella foto di fronte
// stanno nella metà alta, 20% per gli altri visti, 255 per i mai visti. Il campione è la famiglia di pattern più grande.
const { _electron } = require('playwright')
const http = require('node:http'), fs = require('node:fs'), path = require('node:path')

;(async () => {
  const [dir, file, dati] = process.argv.slice(2)
  const esame = { lavori: [] }
  const server = http.createServer((req, res) => { let corpo = ''; req.on('data', (c) => { corpo += c }); req.on('end', () => {
    try {
      const { cartella } = JSON.parse(corpo), info = JSON.parse(fs.readFileSync(path.join(cartella, 'info.json'), 'utf8')), nf = info.nfacce
      if (info.tipo === 'completa') {
        const foto = path.join(cartella, '..', '..', info.foto), fi = JSON.parse(fs.readFileSync(path.join(foto, 'info.json'), 'utf8')), L = fi.LATO
        const camp = fs.readFileSync(path.join(cartella, 'campione.bin')), cop = new Uint8Array(nf).fill(255)
        for (const a of fi.angoli) { const id = new Uint32Array(fs.readFileSync(path.join(foto, `id_${a}.bin`)).buffer.slice(0)); for (let i = 0; i < id.length; i++) { const v = id[i]; if (v && cop[v - 1] === 255) cop[v - 1] = 20 } }
        const id0 = new Uint32Array(fs.readFileSync(path.join(foto, 'id_0.bin')).buffer.slice(0)); for (let i = 0; i < id0.length; i++) if (id0[i] && Math.floor(i / L) < L / 2) cop[id0[i] - 1] = 90
        esame.lavori.push({ campione: camp.reduce((n, x) => n + x, 0), info })
        fs.writeFileSync(path.join(cartella, 'copertura.bin'), cop); fs.writeFileSync(path.join(cartella, 'fatto.json'), '{"secondi":1}')
      } else {
        fs.writeFileSync(info.banco, JSON.stringify({ formato: 'banco-analisi/1', chiave: info.chiave, zone: { formato: 'zone/1', lab: Buffer.alloc(nf, 3).toString('base64'), facce: nf, programma: { codice: 'PRG-0009', versione: 'finto' }, impronta: 'prova', conta: {} } }))
      }
      res.writeHead(200).end('{}')
    } catch (e) { esame.errore = String(e); res.writeHead(500).end('{}') }
  }) })
  await new Promise((ok) => server.listen(0, '127.0.0.1', ok))
  const app = await _electron.launch({ executablePath: dir + '/node_modules/electron/dist/electron', args: ['.', '--no-sandbox', '--use-angle=swiftshader'], cwd: dir, env: { ...process.env, BANCO_DATI: dati, BANCO_RICONOSCITORE: `http://127.0.0.1:${server.address().port}` } })
  const err = []
  const w = await require('./pagina.cjs')(app); w.on('console', m => { if (m.type() === 'error') err.push(m.text().slice(0, 200)) }); w.on('pageerror', e => err.push('pageerror ' + e.message))
  await w.waitForLoadState('domcontentloaded')
  // le voci a scomparsa dell'interfaccia (specifiche 019-020) aperte: le prove cliccano i loro pulsanti
  await w.evaluate(() => document.querySelectorAll('#destra details, #sinistra details').forEach((d) => { d.open = true }))
  await app.evaluate(({ dialog }, f) => { dialog.showOpenDialog = async () => ({ canceled: false, filePaths: [f] }) }, file)
  const out = {}
  await w.click('#bApri')
  await w.waitForFunction(() => [...document.querySelectorAll('#zone li input')].some((x) => /riconoscitore/.test(x.value)), null, { timeout: 600000 })
  // senza famiglie: Completa lo dice
  await w.click('#bCompleta'); await w.waitForTimeout(500); out.senzaScelta = await w.textContent('#avviso')
  if (!(await w.isVisible('#bProssima'))) { await w.click('#bCercaPattern'); await w.waitForFunction(() => document.querySelectorAll('#famiglie li').length > 0, null, { timeout: 300000 }) }
  await w.click('#bProssima'); out.campione = await w.textContent('#contaScelta')
  const t0 = Date.now(); await w.click('#bCompleta')
  await w.waitForFunction(() => /Completato|nessuna isola|BD-|non ha completato/.test(document.getElementById('avviso').textContent), null, { timeout: 120000 })
  out.secondi = (Date.now() - t0) / 1000; out.avviso = await w.textContent('#avviso'); out.dopo = await w.textContent('#contaScelta')
  await w.waitForTimeout(1000); await w.screenshot({ path: dati + '-completa.png' })
  out.esame = esame; out.err = err
  console.log(JSON.stringify(out, null, 1)); await app.close(); server.close()
})().catch(e => { console.error(e); process.exit(1) })
