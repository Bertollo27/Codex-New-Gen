// Prova dello spezzato dei pezzi nella finestra vera (Nico 24/12 14:47): «2 · Zone e pezzi» si apre nella schermata
// dei Pezzi (sagoma al centro, pezzi attorno, elenco a sinistra); tre pezzi accesi dall'elenco tornano al loro posto,
// diventano un gruppo che vola nella sua casella; il gruppo si riapre, si rifinisce col pennello, si chiude; poi la
// schermata degli Strumenti. Foto in <dati>/../pezzi-N.png.
// node prove/pezzi-finestra.cjs <programma> <modello con .pezzi_proposta.json accanto> <cartella dati>
const { _electron } = require('playwright')
;(async () => {
  const [dir, file, dati] = process.argv.slice(2)
  const app = await _electron.launch({ executablePath: dir + '/node_modules/electron/dist/electron', args: ['.', '--no-sandbox', '--use-angle=swiftshader', '--senza-aggiornare'], cwd: dir, env: { ...process.env, BANCO_DATI: dati } })
  const err = []
  const w = await require('./pagina.cjs')(app); w.on('console', m => { if (m.type() === 'error') err.push(m.text().slice(0, 200)) }); w.on('pageerror', e => err.push('pageerror ' + e.message))
  await w.waitForLoadState('domcontentloaded')
  await w.setViewportSize?.({ width: 1600, height: 900 })
  await app.evaluate(({ BrowserWindow }) => { for (const b of BrowserWindow.getAllWindows()) b.setSize(1600, 900) })
  await app.evaluate(({ dialog }, f) => { dialog.showOpenDialog = async () => ({ canceled: false, filePaths: [f] }) }, file)
  const foto = (n) => w.screenshot({ path: `${dati}/../pezzi-${n}.png` })
  const out = {}
  await w.evaluate(() => localStorage.setItem('banco.schermataPezzi', 'pezzi'))
  await w.click('#bApri'); await w.waitForFunction(() => /triangoli/.test(document.getElementById('titolo').textContent), null, { timeout: 300000 })
  await w.click('[data-fase="colore"]')
  try { await w.waitForFunction(() => document.getElementById('attesa').hidden && document.querySelectorAll('#pezziLista li[data-id]').length > 1, null, { timeout: 240000 }) } catch (e) { await foto('errore'); console.log(JSON.stringify({ err, avviso: await w.textContent('#avviso'), info: await w.textContent('#infoPezzi') })); throw e }
  await w.waitForTimeout(2500)
  out.colonna = await w.evaluate(() => ({ disegno: document.getElementById('disegno').hidden, lista: document.getElementById('listaPezzi').hidden, strumenti: document.getElementById('pannelloStrumenti').hidden }))
  out.pezzi = await w.locator('#pezziLista li[data-id]').count()
  out.info = await w.textContent('#infoPezzi')
  await foto(1)
  // tre pezzi dall'elenco: si accendono e tornano al loro posto
  const righe = w.locator('#pezziLista li[data-id]')
  for (const i of [0, 1, 2]) { await righe.nth(i).click(); await w.waitForTimeout(400) }
  out.accesi = await w.textContent('#contaGruppo')
  await w.locator('#pezziLista li[data-id]').nth(4).hover(); await w.waitForTimeout(400)
  await foto(2)
  await w.fill('#nomeGruppoP', 'testa e collo'); await w.click('#bSalvaGruppo'); await w.waitForTimeout(1500)
  out.gruppi = await w.$$eval('#gruppiLista li', l => l.map(x => x.textContent))
  out.dopoSalva = { pezzi: await w.locator('#pezziLista li[data-id]').count(), titolo: await w.textContent('#titoloGruppo') }
  await foto(3)
  // il gruppo si riapre dall'elenco; col pennello si prende un po' di sagoma e si aggiunge
  await w.locator('#gruppiLista li').first().click(); await w.waitForTimeout(800)
  out.aperto = { titolo: await w.textContent('#titoloGruppo'), info: await w.textContent('#infoPezzi'), bottone: await w.textContent('#bSalvaGruppo') }
  await w.click('#strumentiPezzi [data-strumento="pennello"]')
  const box = await w.locator('#vista > canvas').boundingBox(), cx = box.x + box.width / 2, cy = box.y + box.height * 0.3
  await w.mouse.move(cx - 10, cy); await w.mouse.down(); for (let k = 0; k < 12; k++) await w.mouse.move(cx - 10 + k * 3, cy + k * 2); await w.mouse.up(); await w.waitForTimeout(500)
  out.scelta = await w.textContent('#contaSceltaP')
  await foto(4)
  if (!(await w.locator('#bAggiungiAccesi').isDisabled())) { await w.click('#bAggiungiAccesi'); await w.waitForTimeout(1200) }
  out.dopoAggiungi = { accesi: await w.textContent('#contaGruppo'), avviso: await w.evaluate(() => document.getElementById('avviso').textContent) }
  await w.click('#bSalvaGruppo'); await w.waitForTimeout(1200)
  await w.click('#strumentiPezzi [data-strumento="scegli"]')
  // clic su un pezzo staccato nella vista: si accende
  await w.mouse.click(box.x + box.width * 0.12, box.y + box.height * 0.45); await w.waitForTimeout(600)
  out.clicVista = await w.textContent('#contaGruppo')
  await foto(5)
  await w.click('[data-schermata="strumenti"]'); await w.waitForTimeout(1500)
  out.strumenti = await w.evaluate(() => ({ disegno: document.getElementById('disegno').hidden, lista: document.getElementById('listaPezzi').hidden, pannello: document.getElementById('pannelloStrumenti').hidden, zone: document.querySelectorAll('#zone li').length, insiemi: document.getElementById('insiemi').textContent.slice(0, 120) }))
  await foto(6)
  await w.click('[data-schermata="pezzi"]'); await w.waitForTimeout(1200)
  out.err = err; console.log(JSON.stringify(out, null, 1)); await app.close()
})().catch(e => { console.error(e); process.exit(1) })
