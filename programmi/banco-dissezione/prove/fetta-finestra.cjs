// Prova di «✂ Prendi dalla fetta» nella finestra vera (specifica 008): node prove/fetta-finestra.cjs <programma> <modello> <cartella dati>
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
  await w.click('#bApri'); await w.waitForFunction(() => /triangoli/.test(document.getElementById('titolo').textContent) && document.getElementById('attesa').hidden, null, { timeout: 600000 })
  await w.click('[data-fase="punti"]'); await w.click('#bScheletro')
  await w.waitForFunction(() => document.querySelectorAll('#puntiScheletro button').length || /BD-/.test(document.getElementById('avviso').textContent), null, { timeout: 600000 })
  out.chips = await w.textContent('#puntiScheletro'); out.avvisoSk = await w.evaluate(() => document.getElementById('avviso').hidden ? '' : document.getElementById('avviso').textContent)
  const chip = w.locator('#puntiScheletro button', { hasText: new RegExp(process.argv[5] || 'ginocchio') }).first()
  if (!(await chip.count())) { console.log(JSON.stringify(out, null, 1)); await w.screenshot({ path: dati + '-sk.png' }); await app.close(); return }
  await chip.click(); await w.waitForTimeout(500)
  await w.click('#fette button.prendi')
  // il punto della linea dorata della fetta trasversale più vicino al centro
  const c = w.locator('#fette canvas').first(), box = await c.boundingBox()
  const px = await c.evaluate((cv) => { const g = cv.getContext('2d'), W = cv.width, d = g.getImageData(0, 0, W, W).data; let best = null, bd = 1e9
    for (let y = 0; y < W; y++) for (let x = 0; x < W; x++) { const o = (y * W + x) * 4, r = (x - W / 2) ** 2 + (y - W / 2) ** 2; if (d[o] > 190 && d[o + 1] > 140 && d[o + 2] < 110 && r < bd) { bd = r; best = [x / W, y / W] } }
    return best })
  out.lineaTrovata = !!px; await w.screenshot({ path: dati + '-prima.png' })
  if (px) {
    const t0 = Date.now(); await w.mouse.click(box.x + px[0] * box.width, box.y + px[1] * box.height)
    await w.waitForFunction(() => /Dalla fetta|Nessuna linea/.test(document.getElementById('avviso').textContent) && !document.getElementById('avviso').hidden, null, { timeout: 300000 })
    out.ms = Date.now() - t0; out.avviso = await w.textContent('#avviso'); out.scelta = await w.textContent('#contaScelta')
    out.fase = await w.evaluate(() => document.getElementById('faseColore').hidden ? 'punti' : 'colore')
    await w.waitForTimeout(800); await w.screenshot({ path: dati + '-fetta.png' })
  }
  out.info = info.filter((t) => /fetta|Colore:/.test(t)); out.err = err; console.log(JSON.stringify(out, null, 1)); await app.close()
})().catch(e => { console.error(e); process.exit(1) })
