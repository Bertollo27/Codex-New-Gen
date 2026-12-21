// Prova della cronologia delle azioni nella finestra vera (Nico 21/12 23:56): node prove/cronologia-finestra.cjs <programma> <modello> <cartella dati>
// Tre pennellate nella scelta azzurra: la cronologia le elenca, il pulsante del pennello ha il numerino 3, clic sulla
// prima = si torna a subito dopo (due annullate, in grigio), clic su un'annullata = si rifà, Ctrl+Z la segue.
const { _electron } = require('playwright')
;(async () => {
  const [dir, file, dati] = process.argv.slice(2)
  const err = [], out = {}
  const app = await _electron.launch({ executablePath: dir + '/node_modules/electron/dist/electron', args: ['.', '--no-sandbox', '--use-angle=swiftshader'], cwd: dir, env: { ...process.env, BANCO_DATI: dati, BANCO_RICONOSCITORE: 'http://127.0.0.1:9' } })
  const w = await require('./pagina.cjs')(app); w.on('pageerror', e => err.push('pageerror ' + e.message))
  await w.setViewportSize({ width: 1400, height: 900 }); await w.waitForLoadState('domcontentloaded')
  await w.evaluate(() => document.querySelectorAll('#destra details, #sinistra details').forEach((d) => { d.open = true }))
  await app.evaluate(({ dialog }, f) => { dialog.showOpenDialog = async () => ({ canceled: false, filePaths: [f] }); dialog.showMessageBoxSync = () => 1 }, file)
  await w.click('#bApri')
  await w.waitForFunction(() => /triangoli/.test(document.getElementById('titolo').textContent), null, { timeout: 300000 })
  await w.click('[data-fase="colore"]'); await w.waitForFunction(() => document.getElementById('attesa').hidden && !/Preparo/.test(document.getElementById('infoColore').textContent), null, { timeout: 300000 })
  await w.waitForTimeout(1500)
  const pennella = async (dy) => {
    const b = await w.locator('#vista > canvas').boundingBox(), cx = b.x + b.width / 2, cy = b.y + b.height * 0.45 + dy
    await w.click('[data-strumento="pennello"]'); await w.mouse.move(cx - 40, cy); await w.mouse.down(); for (let i = 0; i < 12; i++) await w.mouse.move(cx - 40 + i * 6, cy); await w.mouse.up()
  }
  const stato = () => w.evaluate(() => ({
    voci: [...document.querySelectorAll('#cronologiaZone .voce')].map((v) => (v.classList.contains('annullata') ? '~' : '') + v.textContent.trim()),
    numerino: document.querySelector('#strumentiColore [data-strumento="pennello"]')?.dataset.azioni ?? null,
    scelta: document.getElementById('contaScelta').textContent,
  }))
  await pennella(0); await pennella(40); await pennella(80)
  out.tre = await stato()
  await w.click('#cronologiaZone .voce[data-f="0"]'); await w.waitForTimeout(300); out.tornaAllaPrima = await stato()
  await w.click('#cronologiaZone .voce[data-d="0"]'); await w.waitForTimeout(300); out.rifattaUna = await stato()
  await w.keyboard.press('Control+z'); await w.waitForTimeout(300); out.ctrlZ = await stato()
  await w.screenshot({ path: '/tmp/cronologia.png' })
  out.err = err; console.log(JSON.stringify(out, null, 1)); process.exit(0)
})().catch(e => { console.error(e); process.exit(1) })
