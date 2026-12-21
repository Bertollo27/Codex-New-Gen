// Prova della fase Colore nella finestra vera (specifica 005): node prove/colore-finestra.cjs <programma> <modello> <cartella dati>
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
  let t0 = Date.now(); await w.click('#bApri'); await w.waitForFunction(() => /triangoli/.test(document.getElementById('titolo').textContent), null, { timeout: 300000 })
  await w.click('[data-fase="colore"]')
  await w.waitForFunction(() => document.getElementById('attesa').hidden && !/Preparo/.test(document.getElementById('infoColore').textContent), null, { timeout: 300000 })
  out.apriEColori = Date.now() - t0; out.titolo = await w.textContent('#titolo')
  const box = await w.locator('#vista > canvas').boundingBox(), cx = box.x + box.width / 2, cy = box.y + box.height * 0.45
  t0 = Date.now(); await w.mouse.click(cx, cy); await w.waitForFunction(() => !document.getElementById('sceltaColore').hidden && /^[1-9]/.test(document.getElementById("contaColore").textContent), null, { timeout: 20000 })
  out.clicColoreMs = Date.now() - t0; out.simili = await w.textContent('#contaColore')
  await w.click('#bCola'); await w.waitForTimeout(800); out.colata = await w.textContent('#contaColore')
  await w.click('#bAggiungi'); out.scelta = await w.textContent('#contaScelta')
  await w.click('[data-strumento="pennello"]'); await w.mouse.move(cx - 40, cy + 40); await w.mouse.down(); for (let i = 0; i < 10; i++) await w.mouse.move(cx - 40 + i * 4, cy + 40); await w.mouse.up()
  out.dopoPennello = await w.textContent('#contaScelta')
  await w.keyboard.press('Control+z'); out.dopoAnnulla = await w.textContent('#contaScelta')
  await w.fill('#nomeNuovo', 'prova'); await w.selectOption('#materialeNuovo', 'tessuto'); await w.click('#bRegistra')
  await w.waitForTimeout(1500); out.zone = await w.textContent('#zone'); out.catena = (await w.textContent('#catena')).slice(0, 120)
  await w.click('[data-vista="terracotta"]'); await w.click('#bConfronto'); await w.mouse.move(cx + 30, cy); await w.waitForTimeout(300)
  await w.screenshot({ path: dati + '/../colore.png' })
  await w.click('#zone li button[title^="Fa sparire"]'); await w.waitForTimeout(1200); await w.screenshot({ path: dati + '/../nascosta.png' })
  await w.click('[data-fase="punti"]'); out.puntiVisibile = await w.isVisible('#bScheletro'); await w.click('[data-fase="colore"]')
  t0 = Date.now(); await w.evaluate(() => document.querySelector('#elenco li').click()); await w.waitForFunction(() => document.querySelectorAll('#zone li button').length > 0 && document.getElementById('attesa').hidden, null, { timeout: 300000 }); out.riapri = Date.now() - t0
  out.zoneRiaperte = await w.textContent('#zone')
  out.info = info; out.err = err; console.log(JSON.stringify(out, null, 1)); await app.close()
})().catch(e => { console.error(e); process.exit(1) })
