// Prova della correzione a due pennellate nella finestra vera (specifica 022): node prove/solco-finestra.cjs <programma> <modello> <cartella dati>
const { _electron } = require('playwright')
;(async () => {
  const [dir, file, dati] = process.argv.slice(2)
  const app = await _electron.launch({ executablePath: dir + '/node_modules/electron/dist/electron', args: ['.', '--no-sandbox', '--use-angle=swiftshader', '--senza-aggiornare'], cwd: dir, env: { ...process.env, BANCO_DATI: dati } })
  const err = []
  const w = await require('./pagina.cjs')(app); w.on('console', m => { if (m.type() === 'error') err.push(m.text().slice(0, 200)) }); w.on('pageerror', e => err.push('pageerror ' + e.message))
  await w.waitForLoadState('domcontentloaded')
  await w.evaluate(() => document.querySelectorAll('#destra details, #sinistra details').forEach((d) => { d.open = true }))
  await app.evaluate(({ dialog }, f) => { dialog.showOpenDialog = async () => ({ canceled: false, filePaths: [f] }) }, file)
  const out = {}
  await w.click('#bApri'); await w.waitForFunction(() => /triangoli/.test(document.getElementById('titolo').textContent), null, { timeout: 300000 })
  await w.click('[data-fase="colore"]')
  await w.waitForFunction(() => document.getElementById('attesa').hidden && !/Preparo/.test(document.getElementById('infoColore').textContent), null, { timeout: 300000 })
  await w.evaluate(() => document.querySelectorAll('#destra details, #sinistra details').forEach((d) => { d.open = true }))
  const box = await w.locator('#vista > canvas').boundingBox(), cx = box.x + box.width / 2, cy = box.y + box.height / 2
  const tratto = async (y) => { await w.mouse.move(cx - 40, y); await w.waitForTimeout(100); await w.mouse.down(); for (let i = 0; i < 20; i++) { await w.mouse.move(cx - 40 + i * 4, y); await w.waitForTimeout(16) } await w.mouse.up(); await w.waitForTimeout(300) }
  out.solcoSpentoPrima = await w.isDisabled('#bSolco'); await w.waitForTimeout(3000)
  await w.evaluate(() => { const r = document.getElementById('raggio'); r.value = '6'; r.dispatchEvent(new Event('input')) })
  await w.click('[data-strumento="pennello"]'); await tratto(cy + box.height * 0.05); out.dopoPennello = await w.textContent('#contaScelta')
  await w.click('[data-strumento="vicino"]'); await tratto(cy - box.height * 0.15)
  out.solcoAcceso = !(await w.isDisabled('#bSolco')); out.primaDelTaglio = await w.textContent('#contaScelta')
  await w.screenshot({ path: dati + '/../solco-prima.png' })
  if (out.solcoAcceso) await w.click('#bSolco'); await w.waitForTimeout(500)
  out.dopoIlTaglio = await w.textContent('#contaScelta'); out.avviso = await w.evaluate(() => document.getElementById('avviso')?.textContent ?? '')
  await w.screenshot({ path: dati + '/../solco-dopo.png' })
  await w.keyboard.press('Control+z'); out.dopoAnnulla = await w.textContent('#contaScelta')
  out.err = err; console.log(JSON.stringify(out, null, 1)); await app.close()
})().catch(e => { console.error(e); process.exit(1) })
