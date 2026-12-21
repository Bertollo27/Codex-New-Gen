// Prova di «✋ Segna a mano» nella finestra vera (specifica 012): node prove/segna-finestra.cjs <programma> <modello> <cartella dati> <rif> [clic.json]
// Apre il modello nella fase Punti con una bambola, apre «✋ Segna a mano» e clicca i punti nelle posizioni date
// (pixel della finestra 1400×900, presi da una prima corsa senza clic: la vista di partenza è sempre la stessa).
const { _electron } = require('playwright')
const fs = require('fs')
;(async () => {
  const [dir, file, dati, rif, clicFile] = process.argv.slice(2)
  const clic = clicFile ? JSON.parse(fs.readFileSync(clicFile, 'utf8')) : null
  const app = await _electron.launch({ executablePath: dir + '/node_modules/electron/dist/electron', args: ['.', '--no-sandbox', '--use-angle=swiftshader'], cwd: dir, env: { ...process.env, BANCO_DATI: dati, BANCO_RICONOSCITORE: 'http://127.0.0.1:9' } })
  const err = []
  const w = await require('./pagina.cjs')(app); w.on('console', m => { if (m.type() === 'error') err.push(m.text().slice(0, 200)) }); w.on('pageerror', e => err.push('pageerror ' + e.message))
  await w.setViewportSize({ width: 1400, height: 900 })
  await w.waitForLoadState('domcontentloaded')
  // le voci a scomparsa dell'interfaccia (specifiche 019-020) aperte: le prove cliccano i loro pulsanti
  await w.evaluate(() => document.querySelectorAll('#destra details, #sinistra details').forEach((d) => { d.open = true }))
  const dialogo = (f) => app.evaluate(({ dialog }, f) => { dialog.showOpenDialog = async () => ({ canceled: false, filePaths: [f] }) }, f)
  const out = {}
  await dialogo(file); await w.click('#bApri'); await w.waitForFunction(() => /triangoli/.test(document.getElementById('titolo').textContent), null, { timeout: 300000 })
  await w.click('[data-fase="punti"]'); await w.waitForTimeout(800)
  await dialogo(rif); await w.click('#bPortaBambola'); await w.waitForFunction(() => /pezzi/.test(document.getElementById('infoBambola').textContent), null, { timeout: 60000 })
  await w.waitForTimeout(1500)
  await w.evaluate(() => { document.getElementById('bSegna').closest('details').open = true }); await w.click('#bSegna'); await w.waitForTimeout(300)
  out.barra = await w.textContent('#segnaVista'); out.fattoSpento = await w.isDisabled('#bSegnaFatto')
  await w.screenshot({ path: dati + '-inizio.png' })
  if (!clic) { out.err = err; console.log(JSON.stringify(out, null, 1)); await app.close(); return }
  // un clic sul vuoto: il punto non si mette
  await w.mouse.click(260, 120); out.vuoto = await w.textContent('#segnaMsg')
  // un trascinamento gira il modello e non mette punti
  for (const [n, x, y] of clic) {
    if (n === 'salta') { await w.evaluate(() => { document.getElementById('bSegna').closest('details').open = true }); await w.click('#bSegnaSalta'); continue }
    if (n === 'indietro') { await w.evaluate(() => { document.getElementById('bSegna').closest('details').open = true }); await w.click('#bSegnaIndietro'); continue }
    await w.mouse.click(x, y); await w.waitForTimeout(150)
  }
  out.prima = await w.textContent('#segnaMsg'); out.fattoSpentoDopo = await w.isDisabled('#bSegnaFatto')
  await w.screenshot({ path: dati + '-segnati.png' })
  const t0 = Date.now(); await w.evaluate(() => { document.getElementById('bSegna').closest('details').open = true }); await w.click('#bSegnaFatto')
  await w.waitForFunction(() => document.querySelectorAll('#puntiScheletro button').length > 0, null, { timeout: 60000 })
  out.ms = Date.now() - t0
  out.punti = await w.$$eval('#puntiScheletro button', l => l.map(b => b.textContent + ' · ' + b.title))
  out.info = await w.textContent('#infoScheletro'); out.avviso = await w.textContent('#avviso')
  out.barraNascosta = await w.isHidden('#segnaVista')
  await w.waitForTimeout(1500); await w.screenshot({ path: dati + '-scheletro.png' })
  out.catena = (await w.textContent('#catena')).slice(0, 160)
  out.err = err; console.log(JSON.stringify(out, null, 1)); await app.close()
})().catch(e => { console.error(e); process.exit(1) })
