// Prova dei micropezzi nella finestra (Nico 24/12): entrando in «2 · Zone e pezzi» le schegge sotto la soglia passano
// al pezzo vicino una volta sola, con l'avviso; «↶ Annulla» torna indietro e non si rifà alla riapertura della fase.
// node prove/micropezzi-finestra.cjs <programma> <modello con .pezzi_proposta.json accanto> <cartella dati>
const { _electron } = require('playwright')
;(async () => {
  const [dir, file, dati] = process.argv.slice(2)
  const app = await _electron.launch({ executablePath: dir + '/node_modules/electron/dist/electron', args: ['.', '--no-sandbox', '--use-angle=swiftshader', '--senza-aggiornare'], cwd: dir, env: { ...process.env, BANCO_DATI: dati } })
  const err = []
  const w = await require('./pagina.cjs')(app); w.on('pageerror', e => err.push('pageerror ' + e.message))
  await w.waitForLoadState('domcontentloaded')
  await app.evaluate(({ BrowserWindow }) => { for (const b of BrowserWindow.getAllWindows()) b.setSize(1600, 900) })
  await app.evaluate(({ dialog }, f) => { dialog.showOpenDialog = async () => ({ canceled: false, filePaths: [f] }) }, file)
  const out = {}
  const avvisi = []
  await w.exposeFunction('segnaAvviso', (t) => avvisi.push(t))
  await w.evaluate(() => { const a = document.getElementById('avviso'); new MutationObserver(() => { if (!a.hidden) window.segnaAvviso(a.textContent) }).observe(a, { childList: true, subtree: true, attributes: true }) })
  await w.evaluate(() => localStorage.setItem('banco.schermataPezzi', 'pezzi'))
  await w.click('#bApri'); await w.waitForFunction(() => /triangoli/.test(document.getElementById('titolo').textContent), null, { timeout: 300000 })
  await w.click('[data-fase="colore"]')
  await w.waitForFunction(() => document.getElementById('attesa').hidden && document.querySelectorAll('#pezziLista li[data-id]').length > 1, null, { timeout: 300000 })
  await w.waitForTimeout(3000)
  out.avvisi = avvisi.filter((a) => /Micropezzi|Scansione/.test(a))
  out.pezzi = await w.locator('#pezziLista li[data-id]').count()
  await w.screenshot({ path: `${dati}/../micro-1.png` })
  out.err = err
  console.log(JSON.stringify(out, null, 1))
  await app.close()
})().catch(e => { console.error(e); process.exit(1) })
