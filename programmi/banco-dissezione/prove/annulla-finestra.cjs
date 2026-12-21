// Prova di storico, annulla e bozza nella finestra vera (Nico 21/12 15:57): node prove/annulla-finestra.cjs <programma> <modello> <cartella dati>
// Pennello senza registrare, poi il programma si chiude di botto (SIGKILL): alla riapertura la scelta azzurra torna.
// Poi due pezzi registrati: «↶ Annulla l'ultima modifica» toglie l'ultimo, anche dopo un'altra chiusura di botto;
// «↷ Ripeti» e Ctrl+Y li rimettono.
const { _electron } = require('playwright')
;(async () => {
  const [dir, file, dati] = process.argv.slice(2)
  const avvia = async () => {
    const app = await _electron.launch({ executablePath: dir + '/node_modules/electron/dist/electron', args: ['.', '--no-sandbox', '--use-angle=swiftshader'], cwd: dir, env: { ...process.env, BANCO_DATI: dati, BANCO_RICONOSCITORE: 'http://127.0.0.1:9' } })
    const w = await require('./pagina.cjs')(app); w.on('console', m => { if (m.type() === 'error') err.push(m.text().slice(0, 200)) }); w.on('pageerror', e => err.push('pageerror ' + e.message))
    await w.setViewportSize({ width: 1400, height: 900 }); await w.waitForLoadState('domcontentloaded')
    await w.evaluate(() => document.querySelectorAll('#destra details, #sinistra details').forEach((d) => { d.open = true }))
    await app.evaluate(({ dialog }, f) => { dialog.showOpenDialog = async () => ({ canceled: false, filePaths: [f] }) }, file)
    return { app, w }
  }
  const err = [], out = {}
  const entraColore = async (w, apri) => {
    if (apri) await w.click('#bApri'); else await w.evaluate(() => document.querySelector('#elenco li').click())
    await w.waitForFunction(() => /triangoli/.test(document.getElementById('titolo').textContent), null, { timeout: 300000 })
    await w.click('[data-fase="colore"]'); await w.waitForFunction(() => document.getElementById('attesa').hidden && !/Preparo/.test(document.getElementById('infoColore').textContent), null, { timeout: 300000 })
    await w.waitForTimeout(1500)
  }
  const pennella = async (w, dy) => {
    const b = await w.locator('#vista > canvas').boundingBox(), cx = b.x + b.width / 2, cy = b.y + b.height * 0.45 + dy
    await w.click('[data-strumento="pennello"]'); await w.mouse.move(cx - 40, cy); await w.mouse.down(); for (let i = 0; i < 12; i++) await w.mouse.move(cx - 40 + i * 6, cy); await w.mouse.up()
  }
  let { app, w } = await avvia()
  await entraColore(w, true)
  await pennella(w, 0); out.scelta = await w.textContent('#contaScelta'); await w.waitForTimeout(2500)
  app.process().kill('SIGKILL'); await new Promise(r => setTimeout(r, 1000))
  ;({ app, w } = await avvia())
  await entraColore(w, false)
  out.ritrovata = { scelta: await w.textContent('#contaScelta'), avviso: await w.textContent('#avviso') }
  // due pezzi registrati, poi annulla l'ultimo
  await w.fill('#nomeNuovo', 'primo'); await w.click('#bRegistra'); await w.waitForTimeout(1500)
  await pennella(w, 60); await w.fill('#nomeNuovo', 'secondo'); await w.click('#bRegistra'); await w.waitForTimeout(1500)
  out.pezzi = await w.$$eval('#zone li input[type=text]:not([placeholder])', l => l.map(i => i.value))
  app.process().kill('SIGKILL'); await new Promise(r => setTimeout(r, 1000))
  ;({ app, w } = await avvia())
  await entraColore(w, false)
  out.dopoChiusura = { pezzi: await w.$$eval('#zone li input[type=text]:not([placeholder])', l => l.map(i => i.value)), scelta: await w.textContent('#contaScelta') }
  await w.click('#bAnnullaZone'); await w.waitForTimeout(2500)
  out.annullato = { pezzi: await w.$$eval('#zone li input[type=text]:not([placeholder])', l => l.map(i => i.value)), avviso: await w.textContent('#avviso') }
  await w.keyboard.press('Control+z'); await w.waitForTimeout(2500)
  out.ctrlZ = { pezzi: await w.$$eval('#zone li input[type=text]:not([placeholder])', l => l.map(i => i.value)), avviso: await w.textContent('#avviso') }
  // ↷ RIPETI (Nico 21/12 23:49): il pulsante rimette il primo, Ctrl+Y il secondo; resta anche dopo una chiusura di botto
  const pezzi = () => w.$$eval('#zone li input[type=text]:not([placeholder])', l => l.map(i => i.value))
  await w.click('#bRipetiZone'); await w.waitForTimeout(2500); out.ripetuto = { pezzi: await pezzi(), avviso: await w.textContent('#avviso') }
  await w.keyboard.press('Control+y'); await w.waitForTimeout(2500); out.ctrlY = await pezzi()
  await w.waitForTimeout(1500); app.process().kill('SIGKILL'); await new Promise(r => setTimeout(r, 1000))
  ;({ app, w } = await avvia())
  await entraColore(w, false); out.ripetutoDopoChiusura = await w.$$eval('#zone li input[type=text]:not([placeholder])', l => l.map(i => i.value))
  out.err = err; console.log(JSON.stringify(out, null, 1)); await app.close()
})().catch(e => { console.error(e); process.exit(1) })
