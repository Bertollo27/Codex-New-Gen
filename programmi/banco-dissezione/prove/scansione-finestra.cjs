// Prova della scansione automatica nella finestra vera: node prove/scansione-finestra.cjs <programma> <modello> <cartella dati>
// Un riconoscitore finto (scansione/1) risponde dopo 3 s con una proposta a fasce; all'apertura del modello il Banco
// chiede il lavoro da solo, ripassa e, arrivata la risposta, mostra i pezzi da rivedere sul disegno. Riaperto: niente
// lavoro nuovo.
const { _electron } = require('playwright')
const http = require('node:http'), fs = require('node:fs'), path = require('node:path')
;(async () => {
  const [dir, file, dati] = process.argv.slice(2)
  const lavori = []
  const server = http.createServer((req, res) => {
    let corpo = ''; req.on('data', c => { corpo += c }); req.on('end', () => {
      const { cartella } = JSON.parse(corpo), info = JSON.parse(fs.readFileSync(path.join(cartella, 'info.json'), 'utf8')); lavori.push(info)
      if (info.tipo === 'scansione') setTimeout(() => {
        const n = info.nfacce, lab = Buffer.alloc(n), zona = Buffer.alloc(n), sic = Buffer.alloc(n)
        for (let i = 0; i < n; i++) { zona[i] = Math.floor(i / n * 7); lab[i] = i % 2; sic[i] = 80 }
        fs.writeFileSync(path.join(cartella, info.chiave + '.pezzi_proposta.json'), JSON.stringify({ formato: 'pezzi-proposta/1', tipi: ['corazza', 'pelle'], zone: ['testa', 'busto', 'braccio_sx', 'braccio_dx', 'mano_sx', 'mano_dx', 'gambe'], facce: n, lab: lab.toString('base64'), sicurezza: sic.toString('base64'), zona: zona.toString('base64') }))
        fs.writeFileSync(path.join(cartella, 'fatto.json'), JSON.stringify({ formato: 'pezzi-proposta/1', chiave: info.chiave, facce: n }))
      }, 3000)
      res.writeHead(200).end('{"messo":true}')
    })
  })
  await new Promise(ok => server.listen(0, '127.0.0.1', ok))
  const app = await _electron.launch({ executablePath: dir + '/node_modules/electron/dist/electron', args: ['.', '--no-sandbox', '--use-angle=swiftshader'], cwd: dir, env: { ...process.env, BANCO_DATI: dati, BANCO_RICONOSCITORE: 'http://127.0.0.1:' + server.address().port } })
  const err = []
  const w = await require('./pagina.cjs')(app); w.on('console', m => { if (m.type() === 'error') err.push(m.text().slice(0, 200)) }); w.on('pageerror', e => err.push('pageerror ' + e.message))
  await w.setViewportSize({ width: 1400, height: 900 })
  await w.waitForLoadState('domcontentloaded')
  await app.evaluate(({ dialog }, f) => { dialog.showOpenDialog = async () => ({ canceled: false, filePaths: [f] }) }, file)
  const out = {}
  await w.click('#bApri'); await w.waitForFunction(() => /triangoli/.test(document.getElementById('titolo').textContent), null, { timeout: 300000 })
  await w.click('[data-fase="colore"]'); await w.waitForTimeout(1500)
  out.mentre = await w.textContent('#statoScansione')
  await w.waitForFunction(() => /Scansione a pezzi: \d+ pezzi/.test(document.getElementById('avviso').textContent), null, { timeout: 60000 })
  out.avviso = await w.textContent('#avviso')
  out.dopo = { stato: await w.textContent('#statoScansione'), bottone: await w.$eval('#bScansiona', b => b.hidden ? null : b.textContent) }
  out.zoneDisegno = await w.$$eval('#disegno rect.zona', l => l.map(r => r.getAttribute('class')))
  await w.screenshot({ path: dati + '-scansione.png' })
  await w.evaluate(() => document.querySelector('#elenco li').click()); await w.waitForTimeout(5000)
  out.lavori = lavori.filter(l => l.tipo === 'scansione').map(l => ({ formato: l.formato, nfacce: l.nfacce, modello: path.basename(l.modello) }))
  out.err = err; console.log(JSON.stringify(out, null, 1)); await app.close(); server.close()
})().catch(e => { console.error(e); process.exit(1) })
