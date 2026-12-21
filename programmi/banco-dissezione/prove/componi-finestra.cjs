// Prova di «🧩 Componi» nella finestra vera (Nico 21/12 19:21): due pezzi registrati, accesi col clic, «Fai gruppo»,
// il gruppo resta dopo la riapertura e si riapre. node prove/componi-finestra.cjs <programma> <modello> <cartella dati>
const { _electron } = require('playwright')
;(async () => {
  const [dir, file, dati] = process.argv.slice(2)
  const app = await _electron.launch({ executablePath: dir + '/node_modules/electron/dist/electron', args: ['.', '--no-sandbox', '--use-angle=swiftshader', '--senza-aggiornare'], cwd: dir, env: { ...process.env, BANCO_DATI: dati } })
  const err = []
  const w = await require('./pagina.cjs')(app); w.on('console', m => { if (m.type() === 'error') err.push(m.text().slice(0, 200)) }); w.on('pageerror', e => err.push('pageerror ' + e.message))
  await w.waitForLoadState('domcontentloaded')
  await app.evaluate(({ dialog }, f) => { dialog.showOpenDialog = async () => ({ canceled: false, filePaths: [f] }) }, file)
  const apri = async () => { await w.evaluate(() => document.querySelectorAll('#destra details, #sinistra details').forEach((d) => { d.open = true })) }
  const out = {}
  await apri(); await w.click('#bApri'); await w.waitForFunction(() => /triangoli/.test(document.getElementById('titolo').textContent), null, { timeout: 300000 })
  await w.click('[data-fase="colore"]')
  await w.waitForFunction(() => document.getElementById('attesa').hidden && !/Preparo/.test(document.getElementById('infoColore').textContent), null, { timeout: 300000 })
  await apri(); await w.waitForTimeout(2000)
  await w.evaluate(() => { const r = document.getElementById('raggio'); r.value = '6'; r.dispatchEvent(new Event('input')) })
  const box = await w.locator('#vista > canvas').boundingBox(), cx = box.x + box.width / 2, cy = box.y + box.height / 2
  const tratto = async (y) => { await w.mouse.move(cx - 30, y); await w.waitForTimeout(100); await w.mouse.down(); for (let i = 0; i < 15; i++) { await w.mouse.move(cx - 30 + i * 4, y); await w.waitForTimeout(16) } await w.mouse.up(); await w.waitForTimeout(300) }
  const registra = async (y, nome) => { await w.click('[data-strumento="pennello"]'); await tratto(y); await w.fill('#nomeNuovo', nome); await w.click('#bRegistra'); await w.waitForTimeout(400) }
  await registra(cy + box.height * 0.05, 'cintura'); await registra(cy - box.height * 0.12, 'petto')
  out.pezzi = await w.locator('#zone li').count()
  await w.click('#bComponi'); out.rigaVisibile = await w.isVisible('#rigaGruppo')
  await w.mouse.click(cx, cy + box.height * 0.05); await w.waitForTimeout(200); await w.mouse.click(cx, cy - box.height * 0.12); await w.waitForTimeout(200)
  out.accesi = await w.textContent('#contaAccesi')
  await w.screenshot({ path: dati + '/../componi-accesi.png' })
  await w.fill('#nomeGruppo', 'busto intero'); await w.click('#bFaiGruppo'); await w.waitForTimeout(1500)
  out.gruppi = await w.textContent('#insiemi'); out.dopo = await w.textContent('#contaAccesi')
  await w.screenshot({ path: dati + '/../componi-gruppo.png' })
  // riapertura del modello: il gruppo c'è ancora
  await w.evaluate(() => document.querySelector('#elenco li').click()); await w.waitForFunction(() => document.querySelectorAll('#zone li').length > 0 && document.getElementById('attesa').hidden, null, { timeout: 300000 })
  await w.waitForTimeout(800); out.gruppiRiaperti = await w.textContent('#insiemi')
  await w.click('#insiemi li button[title^="Riapri"]'); await w.waitForTimeout(300); out.riaperto = await w.textContent('#contaAccesi'); out.nomeRiaperto = await w.inputValue('#nomeGruppo')
  out.err = err; console.log(JSON.stringify(out, null, 1)); await app.close()
})().catch(e => { console.error(e); process.exit(1) })
