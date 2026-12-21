// Prova dello spezzato nella finestra vera (specifica 014): node prove/spezzato-finestra.cjs <programma> <modello> <cartella dati> <rif>
// Bambola nel Banco, uno scheletro pulito (braccia in T); «✓ Scheletro ufficiale» → la bambola si monta da sola dentro il
// modello; «✓ Approva il manichino» apre gli strati; 👁 spegne e riaccende lo spezzato.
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
  out.prima = await w.textContent('#infoSpezzato'); out.approvaSpento = await w.isDisabled('#bManichino')
  const t0 = Date.now(); await w.click('#bUfficiale')
  await w.waitForFunction(() => /Controllala/.test(document.getElementById('infoSpezzato').textContent), null, { timeout: 60000 })
  out.ms = Date.now() - t0; await w.waitForTimeout(1500)
  out.dopo = await w.textContent('#infoSpezzato')
  await w.screenshot({ path: dati + '-spezzato.png' })
  await w.click('#bManichino'); await w.waitForTimeout(1500)
  out.approvato = await w.textContent('#infoSpezzato'); out.catena = (await w.textContent('#catena')).replace(/manca/g, '·').slice(0, 400)
  await w.click('#bSpezzato'); await w.waitForTimeout(500); await w.screenshot({ path: dati + '-spento.png' }); await w.click('#bSpezzato')
  out.err = err; console.log(JSON.stringify(out, null, 1)); await app.close()
})().catch(e => { console.error(e); process.exit(1) })
