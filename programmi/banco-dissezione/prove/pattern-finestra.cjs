// Prova dei pattern nella finestra vera (specifica 006): node prove/pattern-finestra.cjs <programma> <modello> <cartella dati>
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
  await w.waitForFunction(() => document.querySelectorAll('#famiglie li').length > 0, null, { timeout: 600000 })
  out.apriEPattern = Date.now() - t0; out.famiglie = await w.$$eval('#famiglie li', l => l.map(x => x.querySelector('input:not([type=checkbox])').value + ' ' + x.querySelector('small').textContent))
  await w.waitForTimeout(1500); await w.screenshot({ path: dati + '-famiglie.png' })
  await w.click('#bProssima'); out.scelta = await w.textContent('#contaScelta'); out.nome = await w.inputValue('#nomeNuovo')
  await w.click('#bRegistra'); await w.waitForTimeout(1500)
  out.dopo = await w.$$eval('#famiglie li small', l => l.map(x => x.textContent)); out.zone = await w.$$eval('#zone li input', l => l.map(x => x.value))
  // dividi la prima famiglia che resta con due clic sul modello
  await w.locator('#famiglie li button[title^="Dividi"]:not([disabled])').first().click()
  const box = await w.locator('#vista > canvas').boundingBox()
  // si prova una griglia di punti finché due cadono dentro la famiglia (il primo e uno lontano)
  const prese = []
  for (let i = 0; i < 60 && prese.length < 2; i++) {
    const x = box.x + box.width * (0.4 + 0.2 * ((i * 7) % 10) / 10), y = box.y + box.height * (0.15 + 0.7 * ((i * 3) % 20) / 20)
    await w.mouse.click(x, y); await w.waitForTimeout(150)
    const a = await w.textContent('#avviso'); if (/Primo esempio|divisa/.test(a) && !prese.includes(a)) prese.push(a)
  }
  await w.waitForTimeout(800); out.dopoDividi = (await w.$$('#famiglie li')).length; out.avviso = await w.textContent('#avviso')
  await w.screenshot({ path: dati + '-dopo.png' })
  t0 = Date.now(); await w.evaluate(() => document.querySelector('#elenco li').click()); await w.waitForFunction(() => document.querySelectorAll('#famiglie li').length > 0 && document.getElementById('attesa').hidden, null, { timeout: 300000 }); out.riapri = Date.now() - t0
  out.famiglieRiaperte = (await w.$$('#famiglie li')).length; out.catena = (await w.textContent('#catena')).slice(0, 160)
  out.info = info; out.err = err; console.log(JSON.stringify(out, null, 1)); await app.close()
})().catch(e => { console.error(e); process.exit(1) })
