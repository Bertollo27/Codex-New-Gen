// Prova della bambola nella finestra vera (specifica 011): node prove/bambola-finestra.cjs <programma> <modello> <cartella dati> <rif donna> <rif uomo>
// Porta le due bambole nel Banco, fa lo scheletro dalle foto e guarda la bambola accanto al modello, nella sua posa.
const { _electron } = require('playwright')
;(async () => {
  const [dir, file, dati, donna, uomo] = process.argv.slice(2)
  const app = await _electron.launch({ executablePath: dir + '/node_modules/electron/dist/electron', args: ['.', '--no-sandbox', '--use-angle=swiftshader'], cwd: dir, env: { ...process.env, BANCO_DATI: dati, BANCO_RICONOSCITORE: 'http://127.0.0.1:9' } })
  const err = []
  const w = await require('./pagina.cjs')(app); w.on('console', m => { if (m.type() === 'error') err.push(m.text().slice(0, 200)) }); w.on('pageerror', e => err.push('pageerror ' + e.message))
  await w.waitForLoadState('domcontentloaded')
  // le voci a scomparsa dell'interfaccia (specifiche 019-020) aperte: le prove cliccano i loro pulsanti
  await w.evaluate(() => document.querySelectorAll('#destra details, #sinistra details').forEach((d) => { d.open = true }))
  const dialogo = (f) => app.evaluate(({ dialog }, f) => { dialog.showOpenDialog = async () => ({ canceled: false, filePaths: [f] }) }, f)
  const out = {}
  await dialogo(file); await w.click('#bApri'); await w.waitForFunction(() => /triangoli/.test(document.getElementById('titolo').textContent), null, { timeout: 300000 })
  await w.click('[data-fase="punti"]'); await w.waitForTimeout(800)
  out.senza = await w.textContent('#infoBambola')
  await dialogo(donna); await w.click('#bPortaBambola'); await w.waitForFunction(() => /pezzi/.test(document.getElementById('infoBambola').textContent), null, { timeout: 60000 })
  out.donna = await w.textContent('#infoBambola')
  await dialogo(uomo); await w.click('#bPortaBambola'); await w.waitForTimeout(2000)
  out.scelte = await w.$$eval('#sceltaBambola button', l => l.map(o => o.textContent)); out.scelta = await w.$eval('#sceltaBambola button.forte', b => b.dataset.chiave)
  await w.screenshot({ path: dati + '-riposo.png' })
  const t0 = Date.now(); await w.click('#bScheletro')
  await w.waitForFunction(() => document.querySelectorAll('#puntiScheletro button').length > 0 || /BD-001[67]/.test(document.getElementById('avviso').textContent), null, { timeout: 600000 })
  out.scheletro = (Date.now() - t0) / 1000 + ' s, ' + await w.textContent('#infoScheletro')
  await w.waitForTimeout(1500); await w.screenshot({ path: dati + '-posa.png' })
  // uno scheletro pulito (lo scheletro dalle foto dell'orco nel container è povero): la bambola a riposo, più grande,
  // braccia in T e ginocchio destro piegato in avanti; riaprendo il modello la bambola deve prendere la stessa posa
  const { leggiRif, puntiBambola } = await import(dir + '/src/bambola/rif.ts')
  const R = puntiBambola(leggiRif(JSON.parse(require('fs').readFileSync(donna, 'utf8')))), k = 1.3, M = {}
  for (const [n, v] of Object.entries(R)) M[n] = v.map((x) => x * k)
  for (const l of ['S', 'D']) { const s = M['spalla_' + l], sg = l === 'S' ? 1 : -1; M['gomito_' + l] = [s[0] + sg * 0.3, s[1], s[2]]; M['polso_' + l] = [s[0] + sg * 0.58, s[1], s[2]] }
  const g = M.ginocchio_D; for (const n of ['caviglia_D', 'collopiede_D', 'punta_D']) { const v = M[n]; M[n] = [v[0], g[1] - (v[2] - g[2]) * 0.3, g[2] + (g[1] - v[1])] }
  const codice = await w.evaluate(() => document.getElementById('titolo').textContent.split(' · ')[1])
  const punti = Object.fromEntries(Object.entries(M).map(([n, v]) => [n, { xyz: v, orig: v, ritoccato: false, viste: [0, 45], scarto_cm: 1 }]))
  out.pulito = await w.evaluate(async ({ codice, punti }) => JSON.stringify(await window.banco.azione('banco.scheletro', { codice, scheletro: { punti } })).slice(0, 120), { codice, punti })
  await w.evaluate(() => document.querySelector('#elenco li').click()); await w.waitForTimeout(5000)
  await w.waitForTimeout(1500); await w.screenshot({ path: dati + '-pulito.png' })
  await w.click('#sceltaBambola button >> nth=1'); await w.waitForTimeout(2500)
  out.uomo = await w.textContent('#infoBambola'); await w.screenshot({ path: dati + '-uomo.png' })
  out.catena = (await w.textContent('#catena')).slice(0, 400)
  // riaprendo, la scelta resta
  await w.evaluate(() => document.querySelector('#elenco li').click()); await w.waitForTimeout(4000); out.riaperta = await w.$eval('#sceltaBambola button.forte', b => b.dataset.chiave)
  out.err = err; console.log(JSON.stringify(out, null, 1)); await app.close()
})().catch(e => { console.error(e); process.exit(1) })
