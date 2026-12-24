// Prova di riga e pennello nello spezzato (Nico 24/12 15:59: «lo strumento a riga mi sembra non funzionare» e «è lento
// quando uso il tool»): nei Pezzi la riga prende la linea (non accende pezzi) prima e dopo il salvataggio del gruppo, anche
// negli Strumenti; il tratto di pennello si misura (ms per passata, con la vista che disegna).
// node prove/pezzi-tratto-finestra.cjs <programma> <modello con .pezzi_proposta.json accanto> <cartella dati>
const { _electron } = require('playwright')
;(async () => {
  const [dir, file, dati] = process.argv.slice(2)
  const app = await _electron.launch({ executablePath: dir + '/node_modules/electron/dist/electron', args: ['.', '--no-sandbox', '--use-angle=swiftshader', '--senza-aggiornare'], cwd: dir, env: { ...process.env, BANCO_DATI: dati } })
  const err = []
  const w = await require('./pagina.cjs')(app); w.on('console', m => { if (m.type() === 'error') err.push(m.text().slice(0, 200)) }); w.on('pageerror', e => err.push('pageerror ' + e.message))
  await w.waitForLoadState('domcontentloaded')
  await app.evaluate(({ BrowserWindow }) => { for (const b of BrowserWindow.getAllWindows()) b.setSize(1600, 900) })
  await app.evaluate(({ dialog }, f) => { dialog.showOpenDialog = async () => ({ canceled: false, filePaths: [f] }) }, file)
  const foto = (n) => w.screenshot({ path: `${dati}/../tratto-${n}.png` })
  const out = {}
  await w.evaluate(() => localStorage.setItem('banco.schermataPezzi', 'pezzi'))
  await w.click('#bApri'); await w.waitForFunction(() => /triangoli/.test(document.getElementById('titolo').textContent), null, { timeout: 300000 })
  await w.click('[data-fase="colore"]')
  await w.waitForFunction(() => document.getElementById('attesa').hidden && document.querySelectorAll('#pezziLista li[data-id]').length > 1, null, { timeout: 300000 })
  await w.waitForTimeout(2500)
  const box = await w.locator('#vista > canvas').boundingBox(), cx = box.x + box.width / 2
  // il punto della sagoma: si cerca sulla colonna centrale una y dove il clic con 👆 trova qualcosa (titolo del cursore)
  let yRiga = box.y + box.height * 0.4
  const riga = async (nome) => {
    await w.click('#strumentiPezzi [data-strumento="linea"]'); await w.waitForTimeout(300)
    const prima = await w.textContent('#contaGruppo')
    for (const fy of [0.3, 0.35, 0.4, 0.45, 0.5]) { await w.mouse.click(cx, box.y + box.height * fy); await w.waitForTimeout(700); if (await w.locator('#sceltaColore').isVisible() && /^[1-9]/.test(await w.textContent('#contaColore'))) { yRiga = box.y + box.height * fy; break } }
    out[nome] = { accesiPrima: prima, accesiDopo: await w.textContent('#contaGruppo'), giallo: await w.evaluate(() => document.getElementById('contaColore').textContent), avviso: await w.evaluate(() => document.getElementById('avviso').hidden ? '' : document.getElementById('avviso').textContent) }
    await w.keyboard.press('Escape')
  }
  await riga('rigaPrima')
  await foto(1)
  await w.click('#strumentiPezzi [data-strumento="scegli"]')
  for (const i of [0, 1]) { await w.locator('#pezziLista li[data-id]').nth(i).click(); await w.waitForTimeout(300) }
  await w.fill('#nomeGruppoP', 'prova'); await w.click('#bSalvaGruppo'); await w.waitForTimeout(1200)
  await w.locator('#gruppiLista li').first().click(); await w.waitForTimeout(600)
  await riga('rigaGruppoAperto')
  // tratto di pennello: 60 movimenti, ms dal primo all'ultimo con la vista che si aggiorna
  await w.click('#strumentiPezzi [data-strumento="pennello"]')
  const y0 = yRiga
  await w.mouse.move(cx, y0); await w.mouse.down()
  const t0 = Date.now(); for (let k = 0; k < 15; k++) await w.mouse.move(cx + k * 2, y0 + k)
  await w.evaluate(() => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r))))
  out.trattoMs = Date.now() - t0
  await w.mouse.up(); await w.waitForTimeout(500)
  out.scelta = await w.textContent('#contaSceltaP')
  await foto(2)
  if (!(await w.locator('#bSvuotaP').isDisabled())) await w.click('#bSvuotaP')
  out.elenco = await w.$$eval('#listaPezzi li[data-id]', l => l.slice(0, 6).map(x => x.className + ' ' + x.textContent))
  await w.click('#bSalvaGruppo'); await w.waitForTimeout(500)
  out.elencoChiuso = await w.$$eval('#listaPezzi li[data-id]', l => l.slice(0, 4).map(x => x.className + ' ' + x.textContent))
  await w.click('[data-schermata="strumenti"]'); await w.waitForTimeout(1200)
  await w.click('#strumentiColore [data-strumento="linea"]')
  for (const fy of [0.3, 0.35, 0.4, 0.45, 0.5]) { await w.mouse.click(cx, box.y + box.height * fy); await w.waitForTimeout(700); if (await w.locator('#sceltaColore').isVisible()) break }
  out.rigaStrumenti = await w.evaluate(() => document.getElementById('contaColore').textContent)
  await foto(3)
  // la riga dopo il pennello, di nuovo nei Pezzi (Nico 24/12 17:19: «non si attiva»)
  await w.click('[data-schermata="pezzi"]'); await w.waitForTimeout(800)
  await w.click('#strumentiPezzi [data-strumento="pennello"]'); await w.mouse.move(cx, yRiga); await w.mouse.down(); await w.mouse.move(cx + 6, yRiga + 4, { steps: 3 }); await w.mouse.up(); await w.waitForTimeout(400)
  await riga('rigaDopoPennello')
  out.err = err; console.log(JSON.stringify(out, null, 1)); await app.close()
})().catch(e => { console.error(e); process.exit(1) })
