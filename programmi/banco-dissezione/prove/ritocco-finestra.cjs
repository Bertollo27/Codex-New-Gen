// Prova del ritocco nella finestra vera (specifica 004): node prove/ritocco-finestra.cjs <cartella del programma> <modello>; dati in /tmp/prova-rit/dati.
const { _electron } = require('playwright')
;(async () => {
  const dir = process.argv[2], file = process.argv[3]
  const app = await _electron.launch({ executablePath: dir + '/node_modules/electron/dist/electron', args: ['.', '--no-sandbox', '--use-angle=swiftshader'], cwd: dir, env: { ...process.env, BANCO_DATI: '/tmp/prova-rit/dati' } })
  const err = []; app.on('window', w => { w.on('pageerror', e => err.push('pageerror ' + e.message)) })
  const w = await require('./pagina.cjs')(app); w.on('console', m => { if (m.type() === 'error') err.push('pagina: ' + m.text().slice(0, 200)) }); w.on('pageerror', e => err.push('pageerror ' + e.message))
  await w.waitForLoadState('domcontentloaded')
  // le voci a scomparsa dell'interfaccia (specifiche 019-020) aperte: le prove cliccano i loro pulsanti
  await w.evaluate(() => document.querySelectorAll('#destra details, #sinistra details').forEach((d) => { d.open = true }))
  await app.evaluate(({ dialog }, f) => { dialog.showOpenDialog = async () => ({ canceled: false, filePaths: [f] }) }, file)
  await w.click('#bApri'); await w.waitForFunction(() => /triangoli/.test(document.getElementById('titolo').textContent), null, { timeout: 120000 })
  let t0 = Date.now(); await w.click('#bScheletro')
  await w.waitForFunction(() => document.querySelectorAll('#puntiScheletro button').length || !document.getElementById('avviso').hidden, null, { timeout: 600000 })
  const tSk = Date.now() - t0, avviso = await w.evaluate(() => document.getElementById('avviso').hidden ? '' : document.getElementById('avviso').textContent)
  const n = await w.locator('#puntiScheletro button').count(), out = { tSk, avviso, punti: n }
  if (n) {
    out.chips = await w.textContent('#puntiScheletro'); await w.locator('#puntiScheletro button', { hasText: /gomito|ginocchio|anca|spalla/ }).first().click()
    out.fette = await w.evaluate(() => !document.getElementById('fette').hidden)
    const r = w.locator('#cursoriPunto input').first()
    await r.evaluate(el => { el.value = '3'; el.dispatchEvent(new Event('input')); el.dispatchEvent(new Event('change')) })
    out.cursore = await w.textContent('#cursoriPunto span')
    t0 = Date.now(); await w.keyboard.press('c'); out.centroMs = Date.now() - t0
    out.dopoC = await w.textContent('#cursoriPunto'); out.avvisoC = await w.evaluate(() => document.getElementById('avviso').hidden ? '' : document.getElementById('avviso').textContent)
    await w.keyboard.press('Control+z'); out.dopoZ = await w.textContent('#cursoriPunto')
    await w.screenshot({ path: '/tmp/prova-rit/ritocco.png' })
    await w.click('#bUfficiale'); await w.waitForFunction(() => /ufficiale/.test(document.getElementById('statoScheletro').textContent), null, { timeout: 20000 })
    out.catena = await w.textContent('#catena')
    await r.evaluate(el => { el.value = '1'; el.dispatchEvent(new Event('input')); el.dispatchEvent(new Event('change')) })
    await w.waitForTimeout(1800); out.statoDopoRitocco = await w.textContent('#statoScheletro'); out.catenaDopo = await w.textContent('#catena')
    // riapertura: lo scheletro ritoccato si rilegge
    await w.evaluate(() => document.querySelector('#elenco li').click()); await w.waitForTimeout(3000); out.chipsRiaperto = await w.textContent('#puntiScheletro')
    await w.screenshot({ path: '/tmp/prova-rit/finale.png' })
  }
  out.err = err; console.log(JSON.stringify(out, null, 1)); await app.close()
})().catch(e => { console.error(e); process.exit(1) })
