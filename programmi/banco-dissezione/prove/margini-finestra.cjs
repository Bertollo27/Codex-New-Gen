// Prova dei margini nella finestra vera (specifica 007): node prove/margini-finestra.cjs <programma> <modello> <cartella dati>
const { _electron } = require('playwright')
;(async () => {
  const [dir, file, dati] = process.argv.slice(2)
  const app = await _electron.launch({ executablePath: dir + '/node_modules/electron/dist/electron', args: ['.', '--no-sandbox', '--use-angle=swiftshader'], cwd: dir, env: { ...process.env, BANCO_DATI: dati } })
  const err = [], info = []
  const w = await require('./pagina.cjs')(app); w.on('console', m => { if (m.type() === 'error') err.push(m.text().slice(0, 200)); if (m.type() === 'info') info.push(m.text()) }); w.on('pageerror', e => err.push('pageerror ' + e.message))
  await w.waitForLoadState('domcontentloaded')
  // le voci a scomparsa dell'interfaccia (specifiche 019-020) aperte: le prove cliccano i loro pulsanti
  await w.evaluate(() => document.querySelectorAll('#destra details, #sinistra details').forEach((d) => { d.open = true }))
  await app.evaluate(({ dialog }, f) => { dialog.showOpenDialog = async () => ({ canceled: false, filePaths: [f] }) }, file)
  const out = {}
  let t0 = Date.now(); await w.click('#bApri')
  await w.waitForFunction(() => document.querySelectorAll('#famiglie li').length > 0 && document.getElementById('attesa').hidden, null, { timeout: 600000 })
  out.apri = Date.now() - t0
  await w.click('#bMostraPattern'); await w.click('#bMargini'); await w.waitForTimeout(1500); await w.screenshot({ path: dati + '-margini.png' })
  const box = await w.locator('#vista > canvas').boundingBox(), punto = (i) => [box.x + box.width * (0.42 + 0.16 * ((i * 7) % 10) / 10), box.y + box.height * (0.2 + 0.6 * ((i * 3) % 20) / 20)]
  // 🪣 Fino ai margini: il primo clic che prende qualcosa
  await w.click('[data-strumento="margini"]')
  for (let i = 0; i < 30; i++) { const [x, y] = punto(i); await w.mouse.click(x, y); await w.waitForTimeout(250); const t = await w.textContent('#contaColore'); if (/^[1-9]/.test(t.trim())) { out.fino = t; break } }
  await w.screenshot({ path: dati + '-fino.png' })
  await w.click('#bAggiungi'); out.scelta = await w.textContent('#contaScelta')
  // 〰 Linea
  await w.click('[data-strumento="linea"]')
  for (let i = 3; i < 33; i++) { const [x, y] = punto(i); await w.mouse.click(x, y); await w.waitForTimeout(250); const t = await w.textContent('#contaColore'); if (/^[1-9]/.test(t.trim()) && /linea/.test(t)) { out.linea = t; break } }
  await w.screenshot({ path: dati + '-linea.png' })
  // 💧 Cola che si ferma ai margini
  await w.click('[data-strumento="colore"]'); const [x, y] = punto(1); await w.mouse.click(x, y); await w.waitForTimeout(400)
  await w.click('#bCola'); await w.waitForTimeout(600); out.colaFerma = await w.textContent('#contaColore')
  await w.click('#bFerma'); await w.waitForTimeout(600); out.colaLibera = await w.textContent('#contaColore')
  // soglia delle pieghe più bassa
  await w.$eval('#sogliaPiega', (r) => { r.value = '20'; r.dispatchEvent(new Event('input')) }); await w.waitForTimeout(800); await w.screenshot({ path: dati + '-pieghe20.png' })
  out.catena = (await w.textContent('#catena')).slice(0, 220)
  t0 = Date.now(); await w.evaluate(() => document.querySelector('#elenco li').click()); await w.waitForFunction(() => document.querySelectorAll('#famiglie li').length > 0 && document.getElementById('attesa').hidden, null, { timeout: 300000 }); out.riapri = Date.now() - t0
  out.info = info.filter((t) => /Margini|margini|linea|colore:|Colore:/.test(t)); out.err = err; console.log(JSON.stringify(out, null, 1)); await app.close()
})().catch(e => { console.error(e); process.exit(1) })
