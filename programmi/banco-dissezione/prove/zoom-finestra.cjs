// Prova dello zoom a barra (Nico 24/12: «vorrei avere lo zoom a barra»): la barra c'è nella vista, trascinarla avvicina
// e allontana la camera, la rotella sul modello muove la barra; anche nei Pezzi. Foto zoom-N.png accanto ai dati.
// node prove/zoom-finestra.cjs <programma> <modello con .pezzi_proposta.json accanto> <cartella dati>
const { _electron } = require('playwright')
;(async () => {
  const [dir, file, dati] = process.argv.slice(2)
  const app = await _electron.launch({ executablePath: dir + '/node_modules/electron/dist/electron', args: ['.', '--no-sandbox', '--use-angle=swiftshader', '--senza-aggiornare'], cwd: dir, env: { ...process.env, BANCO_DATI: dati } })
  const err = []
  const w = await require('./pagina.cjs')(app); w.on('pageerror', e => err.push('pageerror ' + e.message))
  await w.waitForLoadState('domcontentloaded')
  await app.evaluate(({ BrowserWindow }) => { for (const b of BrowserWindow.getAllWindows()) b.setSize(1600, 900) })
  await app.evaluate(({ dialog }, f) => { dialog.showOpenDialog = async () => ({ canceled: false, filePaths: [f] }) }, file)
  const foto = (n) => w.screenshot({ path: `${dati}/../zoom-${n}.png` })
  const pos = () => w.evaluate(() => parseFloat(document.querySelector('.barra-zoom .pomello').style.top))
  const out = {}
  await w.evaluate(() => localStorage.setItem('banco.schermataPezzi', 'pezzi'))
  await w.click('#bApri'); await w.waitForFunction(() => /triangoli/.test(document.getElementById('titolo').textContent), null, { timeout: 300000 })
  await w.waitForTimeout(1500)
  out.barre = await w.locator('.barra-zoom').count()
  out.inizio = await pos()
  const bin = await w.locator('.barra-zoom .binario').boundingBox()
  await w.mouse.move(bin.x + 8, bin.y + bin.height * (out.inizio / 100)); await w.mouse.down()
  await w.mouse.move(bin.x + 8, bin.y + bin.height * 0.55, { steps: 8 }); await w.mouse.up(); await w.waitForTimeout(400)
  out.dopoTrascina = await pos()
  await foto(1)
  const tela = await w.locator('#vista > canvas').boundingBox()
  await w.mouse.move(tela.x + tela.width / 2, tela.y + tela.height / 2)
  // la rotella: stesso passo che giri piano (100) o in fretta (300) (Nico 24/12: «sempre alla velocità massima»)
  const a0 = await pos(); await w.mouse.wheel(0, 100); await w.waitForTimeout(300); const a1 = await pos(); await w.mouse.wheel(0, 300); await w.waitForTimeout(300); const a2 = await pos()
  out.passoPiano = +(a1 - a0).toFixed(2); out.passoFretta = +(a2 - a1).toFixed(2)
  for (let i = 0; i < 4; i++) { await w.mouse.wheel(0, 100); await w.waitForTimeout(80) }
  await w.waitForTimeout(400)
  out.dopoRotella = await pos()
  await w.click('[data-fase="colore"]')
  try { await w.waitForFunction(() => document.getElementById('attesa').hidden && document.querySelectorAll('#pezziLista li[data-id]').length > 1, null, { timeout: 120000 }) } catch (e) { out.stato = await w.evaluate(() => ({ attesa: document.getElementById('attesa').hidden, testoAttesa: document.getElementById('attesa').textContent, pezzi: document.querySelectorAll('#pezziLista li').length, avviso: document.getElementById('avviso').textContent })); await foto('errore'); console.log(JSON.stringify(out)); await app.close(); return }
  await w.waitForTimeout(2500)
  out.pezziInizio = await pos()
  await foto(2); await w.click('.barra-zoom > span:first-child'); await w.click('.barra-zoom > span:first-child'); await w.waitForTimeout(400)
  out.pezziDopoPiu = await pos()
  await foto(3)
  out.err = err
  console.log(JSON.stringify(out, null, 1))
  await app.close()
})().catch(e => { console.error(e); process.exit(1) })
