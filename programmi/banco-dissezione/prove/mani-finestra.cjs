// Prova delle mani nella finestra vera (specifica 013): node prove/mani-finestra.cjs <programma> <modello> <cartella dati> <rif>
// Bambola nel Banco, uno scheletro pulito (braccia in T), poi «🖐 Mano sx»: 21 punti, vista da vicino, C su una nocca,
// Ctrl+Z due volte (toglie il C, poi la mano).
const { _electron } = require('playwright')
const fs = require('fs')
;(async () => {
  const [dir, file, dati, rif] = process.argv.slice(2)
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
  await w.click('#disegno .schermate button:has-text("Mano sx")'); out.senza = await w.textContent('#avviso')
  await dialogo(rif); await w.click('#bPortaBambola'); await w.waitForFunction(() => /pezzi/.test(document.getElementById('infoBambola').textContent), null, { timeout: 60000 })
  // lo scheletro pulito: la bambola a riposo più grande, braccia in T
  const { leggiRif, puntiBambola } = await import(dir + '/src/bambola/rif.ts')
  const R = puntiBambola(leggiRif(JSON.parse(fs.readFileSync(rif, 'utf8')))), k = 1.3, M = {}
  for (const [n, v] of Object.entries(R)) M[n] = v.map((x) => x * k)
  for (const l of ['S', 'D']) { const s = M['spalla_' + l], sg = l === 'S' ? 1 : -1; M['gomito_' + l] = [s[0] + sg * 0.3, s[1], s[2]]; M['polso_' + l] = [s[0] + sg * 0.58, s[1], s[2]] }
  const codice = await w.evaluate(() => document.getElementById('titolo').textContent.split(' · ')[1])
  // (come se fosse segnato a mano: si salva come scheletro del modello)
  delete M.testa; delete M.collopiede_S; delete M.collopiede_D
  const punti = Object.fromEntries(Object.entries(M).map(([n, v]) => [n, { xyz: v, viste: [], scarto_cm: 0, segnato: true }]))
  out.scheletro = await w.evaluate(async ({ codice, punti }) => (await window.banco.azione('banco.scheletro-segnato', { codice, nome: 'orco.glb', base: 0, bambola: null, punti })).ok, { codice, punti })
  await w.evaluate(() => document.querySelector('#elenco li').click()); await w.waitForTimeout(5000)
  const t0 = Date.now(); await w.click('#disegno .schermate button:has-text("Mano sx")'); out.ms = Date.now() - t0
  await w.waitForTimeout(800)
  out.avviso = await w.textContent('#avviso')
  out.riquadro = await w.$$eval('#puntiScheletro summary', l => l.map(s => s.textContent))
  out.scelto = await w.textContent('#nomePunto')
  await w.screenshot({ path: dati + '-mano.png' })
  // C su una nocca: va nello spessore dorso-palmo (o avvisa se lì non c'è il modello)
  await w.evaluate(() => { document.getElementById('puntiScheletro').closest('details').open = true }); await w.click('#puntiScheletro details[open] button:has-text("nocca medio sx")', { timeout: 5000 }); await w.waitForTimeout(300)
  const prima = await w.evaluate(() => document.getElementById('cursoriPunto').textContent)
  await w.keyboard.press('c'); await w.waitForTimeout(500)
  out.dopoC = { prima, dopo: await w.evaluate(() => document.getElementById('cursoriPunto').textContent), avviso: await w.textContent('#avviso') }
  await w.screenshot({ path: dati + '-nocca.png' })
  await w.keyboard.press('Control+z'); await w.waitForTimeout(300); await w.keyboard.press('Control+z'); await w.waitForTimeout(1500)
  out.dopoAnnulla = await w.$$eval('#puntiScheletro summary', l => l.map(s => s.textContent))
  // di nuovo la mano, poi si riapre il modello: la mano resta e la bambola accanto la segue
  await w.click('#disegno .schermate button:has-text("Mano sx")'); await w.waitForTimeout(2000)
  await w.evaluate(() => document.querySelector('#elenco li').click()); await w.waitForTimeout(5000)
  out.riaperta = await w.$$eval('#puntiScheletro summary', l => l.map(s => s.textContent))
  await w.screenshot({ path: dati + '-bambola.png' })
  out.err = err; console.log(JSON.stringify(out, null, 1)); await app.close()
})().catch(e => { console.error(e); process.exit(1) })
