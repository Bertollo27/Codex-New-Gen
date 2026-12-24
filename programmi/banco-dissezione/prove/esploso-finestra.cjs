// Prova dell'esploso dei pezzi nella finestra vera (Nico 24/12): il modello con la scansione accanto si apre in
// «Zone e pezzi» già esploso; un clic su un pezzo lo rimette al suo posto e lo accende; «Fai gruppo» lo tiene insieme.
// node prove/esploso-finestra.cjs <programma> <modello con .pezzi_proposta.json accanto> <cartella dati>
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
  await w.waitForFunction(() => document.getElementById('attesa').hidden && !/Preparo/.test(document.getElementById('infoColore').textContent) && document.querySelectorAll('#zone li').length > 1, null, { timeout: 300000 })
  await apri(); await w.waitForTimeout(3000)
  out.pezzi = await w.locator('#zone li').count()
  // l'esploso è acceso di base; una prova di prima può averlo spento (localStorage): si riaccende
  if (!(await w.evaluate(() => document.getElementById('bEsploso').classList.contains('forte')))) { await w.click('#bEsploso'); await w.waitForTimeout(1500) }
  out.esplosoAcceso = await w.evaluate(() => document.getElementById('bEsploso').classList.contains('forte'))
  out.info = await w.textContent('#infoRevisione')
  await w.screenshot({ path: dati + '/../esploso-1.png' })
  const box = await w.locator('#vista > canvas').boundingBox(), cx = box.x + box.width / 2, cy = box.y + box.height / 2
  // clic su ciò che sta al centro (busto): si accende e torna al suo posto
  for (const [dx, dy] of [[0, -0.1], [0, 0.05], [0.12, -0.15]]) { await w.mouse.click(cx + box.width * dx, cy + box.height * dy); await w.waitForTimeout(600) }
  out.accesi = await w.textContent('#contaAccesi')
  await w.screenshot({ path: dati + '/../esploso-2.png' })
  out.riga = await w.evaluate(() => ({ riga: document.getElementById('rigaGruppo').hidden, conta: document.getElementById('contaAccesi').textContent, esp: document.getElementById('bEsploso').className, info: document.getElementById('infoRevisione').textContent })); console.log(JSON.stringify(out))
  await w.fill('#nomeGruppo', 'prova'); await w.click('#bFaiGruppo'); await w.waitForTimeout(2500)
  out.gruppi = await w.textContent('#insiemi')
  await w.screenshot({ path: dati + '/../esploso-3.png' })
  await w.click('#bEsploso'); await w.waitForTimeout(800); out.spento = await w.evaluate(() => !document.getElementById('bEsploso').classList.contains('forte'))
  await w.screenshot({ path: dati + '/../esploso-4.png' })
  out.err = err; console.log(JSON.stringify(out, null, 1)); await app.close()
})().catch(e => { console.error(e); process.exit(1) })
