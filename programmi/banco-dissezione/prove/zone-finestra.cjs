// Prova di «Zone e pezzi» nella finestra vera (specifica 020): node prove/zone-finestra.cjs <programma> <modello> <cartella dati>
// Una scansione a pezzi finta (7 zone del corpo a fasce di triangoli) entra con «Importa analisi»; il disegno mostra le
// zone da rivedere; si sceglie il busto, si prende col pennello e si mette in un altro pezzo (⤵), gruppo e tag, conferma;
// riaperto il modello resta tutto.
const { _electron } = require('playwright')
;(async () => {
  const [dir, file, dati] = process.argv.slice(2)
  const app = await _electron.launch({ executablePath: dir + '/node_modules/electron/dist/electron', args: ['.', '--no-sandbox', '--use-angle=swiftshader'], cwd: dir, env: { ...process.env, BANCO_DATI: dati, BANCO_RICONOSCITORE: 'http://127.0.0.1:9' } })
  const err = []
  const w = await require('./pagina.cjs')(app); w.on('console', m => { if (m.type() === 'error') err.push(m.text().slice(0, 200)) }); w.on('pageerror', e => err.push('pageerror ' + e.message))
  await w.setViewportSize({ width: 1400, height: 900 })
  await w.waitForLoadState('domcontentloaded')
  await app.evaluate(({ dialog }, f) => { dialog.showOpenDialog = async () => ({ canceled: false, filePaths: [f] }) }, file)
  const out = {}
  await w.click('#bApri'); await w.waitForFunction(() => /triangoli/.test(document.getElementById('titolo').textContent), null, { timeout: 300000 })
  const [, codice, tri] = await w.evaluate(() => document.getElementById('titolo').textContent.split(' · '))
  const n = Number(tri.replace(/\D/g, ''))
  // la scansione finta: il modello a fasce, ogni zona del corpo con due tipi, qualche triangolo mai visto
  const lab = Buffer.alloc(n), zona = Buffer.alloc(n), sic = Buffer.alloc(n)
  for (let i = 0; i < n; i++) { zona[i] = Math.floor(i / n * 7); lab[i] = i % 97 === 0 ? 255 : (i % 2 ? 1 : 0) + (zona[i] % 2 ? 2 : 0); sic[i] = i % 3 ? 80 : 40 }
  const json = { formato: 'pezzi-proposta/1', tipi: ['elmo', 'corazza', 'stivale', 'pelle'], zone: ['testa', 'busto', 'braccio_sx', 'braccio_dx', 'mano_sx', 'mano_dx', 'gambe'], facce: n, lab: lab.toString('base64'), sicurezza: sic.toString('base64'), zona: zona.toString('base64'), firma: { programma: 'prova' } }
  out.importa = await w.evaluate(async ({ codice, json }) => (await window.banco.azione('banco.importa', { codice, json })).valore, { codice, json })
  await w.evaluate(() => document.querySelector('#elenco li').click()); await w.waitForTimeout(4000)
  await w.click('[data-fase="colore"]'); await w.waitForTimeout(3000)
  out.avviso = await w.evaluate(() => document.getElementById('avviso').textContent)
  out.zoneDisegno = await w.$$eval('#disegno rect.zona', l => l.map(r => r.getAttribute('class')))
  await w.click('#disegno rect.zona >> nth=1'); await w.waitForTimeout(1500)
  out.scelta = { nome: await w.textContent('#nomeCorpo'), conto: await w.textContent('#contoCorpo'), pezzi: await w.$$eval('#zone li input[type=text]:not([placeholder])', l => l.map(i => i.value)) }
  await w.screenshot({ path: dati + '-busto.png' })
  // pennello: una passata al centro del modello, poi ⤵ sul secondo pezzo
  await w.click('[data-strumento="pennello"]')
  const r = await w.$eval('#vista > canvas', c => { const b = c.getBoundingClientRect(); return { x: b.left + b.width / 2, y: b.top + b.height / 2 } })
  await w.mouse.move(r.x - 40, r.y); await w.mouse.down(); for (let k = 0; k <= 8; k++) await w.mouse.move(r.x - 40 + k * 10, r.y); await w.mouse.up(); await w.waitForTimeout(500)
  out.sceltaAzzurra = await w.textContent('#contaScelta')
  const prima = await w.$$eval('#zone li small', l => l.map(s => s.textContent))
  await w.click('#zone li >> nth=1 >> button:has-text("⤵")'); await w.waitForTimeout(800)
  out.metti = { prima, dopo: await w.$$eval('#zone li small', l => l.map(s => s.textContent)), avviso: await w.textContent('#avviso') }
  // gruppo e tag, conferma
  await w.selectOption('#zone li >> nth=0 >> .classifica select', 'Armatura')
  await w.fill('#zone li >> nth=0 >> .classifica input', 'metallo, simmetrico'); await w.press('#zone li >> nth=0 >> .classifica input', 'Enter')
  await w.click('#bConferma'); await w.waitForTimeout(1500)
  out.dopoConferma = { disegno: await w.$$eval('#disegno rect.zona', l => l.map(r => r.getAttribute('class'))), conto: await w.textContent('#contoCorpo') }
  await w.screenshot({ path: dati + '-confermata.png' })
  // riaperto: confermata, gruppo e tag restano; la scansione non torna due volte
  await w.evaluate(() => document.querySelector('#elenco li').click()); await w.waitForTimeout(5000)
  await w.click('#disegno rect.zona >> nth=1'); await w.waitForTimeout(1000)
  out.riaperto = { classe: await w.$eval('#disegno rect.zona >> nth=1', r => r.getAttribute('class')), gruppo: await w.$eval('#zone li .classifica select', s => s.value), tag: await w.$eval('#zone li .classifica input', i => i.value), pezzi: await w.$$eval('#zone li', l => l.length) }
  // modello a livelli (Nico 21/12): «🗂 Salva a livelli» da tutto il modello → <nome>.livelli.glb accanto all'originale
  await w.click('#bTuttoModello'); await w.waitForTimeout(800)
  out.bLivelli = await w.$eval('#bLivelli', b => !b.hidden)
  await w.click('#bLivelli'); await w.waitForFunction(() => /livelli salvato|non si è salvato/.test(document.getElementById('avviso').textContent), null, { timeout: 120000 })
  out.avvisoLivelli = await w.textContent('#avviso')
  const fs = require('fs'), path = require('path'), fl = path.join(path.dirname(file), path.basename(file, path.extname(file)) + '.livelli.glb')
  if (fs.existsSync(fl)) {
    const b = fs.readFileSync(fl), j = JSON.parse(b.subarray(20, 20 + b.readUInt32LE(12)).toString('utf8'))
    const sc = j.scenes[j.scene ?? 0]
    out.livelli = { byte: b.length, magia: b.subarray(0, 4).toString(), scena: sc.extras, gruppi: sc.nodes.map(i => ({ nome: j.nodes[i].name, figli: (j.nodes[i].children ?? []).map(c => ({ nome: j.nodes[c].name, extras: j.nodes[c].extras ?? (j.nodes[c].mesh != null ? j.meshes[j.nodes[c].mesh].extras : null) })) })) }
  } else out.livelli = 'manca ' + fl
  out.err = err; console.log(JSON.stringify(out, null, 1)); await app.close()
})().catch(e => { console.error(e); process.exit(1) })
