// Prova del disegno di riferimento nella finestra vera (specifica 019): node prove/disegno-finestra.cjs <programma> <modello> <cartella dati> <rif>
// Libreria che si chiude e resta chiusa; scheletro pulito; schermata Braccia: punto scelto sul disegno, clic sul
// modello = piazzato e il prossimo si sceglie da solo; «⊙ Al centro» coi centimetri; doppio clic = centra; mano sx dal disegno.
const { _electron } = require('playwright')
const fs = require('fs')
;(async () => {
  const [dir, file, dati, rif] = process.argv.slice(2)
  const avvia = () => _electron.launch({ executablePath: dir + '/node_modules/electron/dist/electron', args: ['.', '--no-sandbox', '--use-angle=swiftshader'], cwd: dir, env: { ...process.env, BANCO_DATI: dati, BANCO_RICONOSCITORE: 'http://127.0.0.1:9' } })
  let app = await avvia()
  const err = []
  let w = await require('./pagina.cjs')(app); w.on('console', m => { if (m.type() === 'error') err.push(m.text().slice(0, 200)) }); w.on('pageerror', e => err.push('pageerror ' + e.message))
  await w.setViewportSize({ width: 1400, height: 900 })
  await w.waitForLoadState('domcontentloaded')
  const dialogo = (f) => app.evaluate(({ dialog }, f) => { dialog.showOpenDialog = async () => ({ canceled: false, filePaths: [f] }) }, f)
  const out = {}
  await dialogo(file); await w.click('#bApri'); await w.waitForFunction(() => /triangoli/.test(document.getElementById('titolo').textContent), null, { timeout: 300000 })
  await w.click('[data-fase="punti"]'); await w.waitForTimeout(800)
  await dialogo(rif); await w.click('#bPortaBambola'); await w.waitForFunction(() => /pezzi/.test(document.getElementById('infoBambola').textContent), null, { timeout: 60000 })
  const { leggiRif, puntiBambola } = await import(dir + '/src/bambola/rif.ts')
  const R = puntiBambola(leggiRif(JSON.parse(fs.readFileSync(rif, 'utf8')))), k = 1.3, M = {}
  for (const [n, v] of Object.entries(R)) M[n] = v.map((x) => x * k)
  for (const l of ['S', 'D']) { const s = M['spalla_' + l], sg = l === 'S' ? 1 : -1; M['gomito_' + l] = [s[0] + sg * 0.3, s[1], s[2]]; M['polso_' + l] = [s[0] + sg * 0.58, s[1], s[2]] }
  delete M.testa; delete M.collopiede_S; delete M.collopiede_D
  const codice = await w.evaluate(() => document.getElementById('titolo').textContent.split(' · ')[1])
  const punti = Object.fromEntries(Object.entries(M).map(([n, v]) => [n, { xyz: v, viste: [], scarto_cm: 0, segnato: !/^(spalla|gomito|polso)/.test(n) }]))
  out.scheletro = await w.evaluate(async ({ codice, punti }) => (await window.banco.azione('banco.scheletro-segnato', { codice, nome: 'orco.glb', base: 0, bambola: null, punti })).ok, { codice, punti })
  await w.click('#bLibreria'); await w.click('#elenco li'); await w.waitForTimeout(5000)
  out.libreriaDopoApertura = await w.evaluate(() => getComputedStyle(document.getElementById('sinistra')).display)
  // un punto che le foto non hanno trovato (collo del piede): si sceglie dal disegno e il clic sul modello lo aggiunge
  const rv = await w.$eval('#vista > canvas', c => { const b = c.getBoundingClientRect(); return { x: b.left + b.width / 2, y: b.top + b.height / 2 } })
  await w.click('#disegno .schermate button:has-text("Gambe")'); await w.waitForTimeout(1500)
  const mancaPrima = await w.$$eval('#disegno circle.manca', l => l.length)
  await w.click('#disegno circle.manca >> nth=0'); await w.waitForTimeout(500)
  const avvisoManca = await w.textContent('#avviso')
  // al centro delle gambe si cade fra le due: si prova un po' più a lato finché il clic tocca il modello
  for (const dx of [0, 40, -40, 80, -80, 120, -120]) { await w.mouse.click(rv.x + dx, rv.y); await w.waitForTimeout(700); if (await w.$$eval('#disegno circle.manca', l => l.length) < mancaPrima) break }
  await w.waitForTimeout(1500)
  const salvato = await w.evaluate(async (codice) => Object.keys((await window.banco.azione('banco.leggi', { codice, voce: 'scheletro' })).valore.dati.punti).filter(k => k.startsWith('collopiede')), codice)
  // salvataggio che fallisce (fascicolo rotto per finta): l'avviso resta fisso finché un salvataggio non riesce
  const ff = require('node:path').join(dati, 'fascicoli', codice, 'fascicolo.json'), buono = fs.readFileSync(ff)
  fs.writeFileSync(ff, '{rotto'); await w.click('#disegno circle.punto >> nth=0'); await w.waitForTimeout(300)
  for (const dx of [0, 40, -40, 80]) { await w.mouse.click(rv.x + dx, rv.y + 30); await w.waitForTimeout(400) }
  await w.waitForTimeout(3000)
  const nonSalvato = { avviso: await w.textContent('#avviso'), visibile: await w.isVisible('#nonSalvato'), testo: await w.textContent('#nonSalvato') }
  fs.writeFileSync(ff, buono); await w.click('#disegno circle.punto >> nth=0'); await w.mouse.click(rv.x + 3, rv.y + 30); await w.waitForTimeout(2500)
  nonSalvato.dopo = await w.isVisible('#nonSalvato')
  out.nonSalvato = nonSalvato
  out.mancante = { mancaPrima, avvisoManca, mancaDopo: await w.$$eval('#disegno circle.manca', l => l.length), salvato }
  // schermata Braccia: si accendono solo 6 punti
  await w.click('#disegno .schermate button:has-text("Braccia")'); await w.waitForTimeout(1500)
  out.puntiAccesi = await w.$$eval('#disegno circle.punto', l => l.length)
  out.sceltoDaSolo = await w.textContent('#nomePunto')
  out.centro = await w.textContent('#bCentro')
  await w.click('#disegno circle.punto >> nth=1'); await w.waitForTimeout(800)
  out.sceltoDalDisegno = await w.textContent('#nomePunto')
  out.inAlto = { visibile: await w.isVisible('#puntoInCorso'), testo: await w.textContent('#puntoInCorso') }
  // clic al centro della vista = piazzato; il prossimo si sceglie da solo
  const r = await w.$eval('#vista > canvas', c => { const b = c.getBoundingClientRect(); return { x: b.left + b.width / 2, y: b.top + b.height / 2 } })
  const t0 = Date.now(); await w.mouse.click(r.x, r.y); out.msPiazza = Date.now() - t0; await w.waitForTimeout(800)
  out.dopoPiazza = { scelto: await w.textContent('#nomePunto'), verdi: await w.$$eval('#disegno circle.fatto', l => l.length), conto: await w.textContent('#disegno .schermate button.forte') }
  // il punto piazzato è già al centro del volume: riscelto, «⊙ Al centro» dice pochi millimetri
  await w.mouse.move(r.x + 30, r.y + 10); await w.waitForTimeout(400)
  await w.click('#disegno circle.punto >> nth=1'); await w.waitForTimeout(800)
  out.centroDopoPiazza = await w.textContent('#bCentro')
  await w.click('#disegno circle.punto >> nth=2'); await w.waitForTimeout(500)
  await w.screenshot({ path: dati + '-braccia.png' })
  // doppio clic: centra
  // doppio clic: piazza una volta sola (il punto scelto) e centra la camera lì
  const primaDoppio = await w.textContent('#nomePunto')
  await w.mouse.dblclick(r.x, r.y - 60); await w.waitForTimeout(800)
  out.doppio = { primaDoppio, dopo: await w.textContent('#nomePunto'), verdi: await w.$$eval('#disegno circle.fatto', l => l.length), avviso: await w.evaluate(() => document.getElementById('avviso').hidden ? '' : document.getElementById('avviso').textContent) }
  await w.screenshot({ path: dati + '-centra.png' })
  // la mano sx dal disegno: 20 punti, senza tutto schermo
  await w.click('#disegno .schermate button:has-text("Mano sx")'); await w.waitForTimeout(2000)
  out.mano = { punti: await w.$$eval('#disegno svg.mano circle.punto', l => l.length), avviso: await w.textContent('#avviso'), scelto: await w.textContent('#nomePunto') }
  await w.screenshot({ path: dati + '-mano.png' })
  // la libreria si riapre col pulsante; al riavvio è aperta per scegliere il modello
  await w.click('#bLibreria'); await w.waitForTimeout(300)
  out.libreriaRiaperta = await w.evaluate(() => getComputedStyle(document.getElementById('sinistra')).display)
  await app.close()
  app = await avvia(); w = await require('./pagina.cjs')(app); await w.waitForLoadState('domcontentloaded'); await w.waitForTimeout(1500)
  out.dopoRiavvio = { libreria: await w.evaluate(() => getComputedStyle(document.getElementById('sinistra')).display), passo: await w.textContent('#fasi button.forte') }
  await w.screenshot({ path: dati + '-riavvio.png' })
  out.err = err; console.log(JSON.stringify(out, null, 1)); await app.close()
})().catch(e => { console.error(e); process.exit(1) })
