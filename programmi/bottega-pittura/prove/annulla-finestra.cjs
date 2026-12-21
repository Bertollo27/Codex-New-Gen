// Prova di salvataggi e annulla nella finestra vera (Nico 21/12): node prove/annulla-finestra.cjs <programma> <pacchetto> <cartella dati>
// Aggiunge lo stile, lo toglie, chiude di botto (SIGKILL), riapre: «↶ Annulla» e Ctrl+Z tornano indietro dallo storico.
// Poi rompe la cartella dello storico (un file al suo posto: il salvataggio non riesce): l'avviso «⚠ Non salvato» resta fisso finché un salvataggio riesce.
const { _electron } = require('playwright')
const { renameSync, writeFileSync, rmSync } = require('node:fs')
;(async () => {
  const [dir, pacchetto, dati] = process.argv.slice(2)
  const err = [], out = globalThis.__out = {}
  const avvia = async () => {
    const app = await _electron.launch({ executablePath: dir + '/node_modules/electron/dist/electron', args: ['.', '--no-sandbox', '--senza-aggiornare'], cwd: dir, env: { ...process.env, BOTTEGA_DATI: dati } })
    // la prima finestra è la striscia delle schede: la pagina della Bottega è una delle altre
    await app.firstWindow(); let w
    for (let i = 0; i < 100 && !w; i++) { w = app.context().pages().find((p) => /pagina\/index\.html\?scheda=bottega/.test(p.url())); if (!w) await new Promise((r) => setTimeout(r, 200)) }
    w.on('pageerror', (e) => err.push('pageerror ' + e.message)); await w.waitForLoadState('domcontentloaded')
    await app.evaluate(({ dialog }, f) => { dialog.showOpenDialog = async () => ({ canceled: false, filePaths: [f] }) }, pacchetto)
    await w.waitForTimeout(800)
    return { app, w }
  }
  const stato = async (w) => ({ annulla: await w.textContent('#bAnnulla'), ripeti: await w.textContent('#bRipeti'), stili: await w.$$eval('#stili li', (l) => l.map((x) => x.textContent)), nonSalvato: await w.$eval('#nonSalvato', (n) => n.hidden ? '' : n.textContent) })
  let { app, w } = await avvia()
  out.inizio = await stato(w)
  await w.click('#bAggiungi'); await w.waitForTimeout(800)
  await w.click('text=Togli dalla bottega'); await w.waitForTimeout(800)
  out.dopoTogli = await stato(w)
  app.process().kill('SIGKILL'); await new Promise((r) => setTimeout(r, 800))
  ;({ app, w } = await avvia())
  out.riaperto = await stato(w)
  await w.click('#bAnnulla'); await w.waitForTimeout(800)
  out.annullato = await stato(w)
  await w.keyboard.press('Control+z'); await w.waitForTimeout(800)
  out.ctrlZ = await stato(w)
  await w.keyboard.press('Control+y'); await w.waitForTimeout(800)
  out.ctrlY = await stato(w)
  await w.click('#bRipeti'); await w.waitForTimeout(800)
  out.ripeti = await stato(w)
  await w.click('#bAnnulla'); await w.waitForTimeout(500); await w.click('#bAnnulla'); await w.waitForTimeout(800)
  await w.click('#bAggiungi'); await w.waitForTimeout(800)
  const sto = dati + '/storico/catalogo'; renameSync(sto, sto + '.via'); writeFileSync(sto, 'non una cartella')
  await w.click('text=Togli dalla bottega'); await w.waitForTimeout(800)
  out.nonScrivibile = await stato(w); 
  rmSync(sto); renameSync(sto + '.via', sto)
  await w.click('text=Togli dalla bottega'); await w.waitForTimeout(800)
  out.diNuovoScrivibile = await stato(w)
  out.err = err; console.log(JSON.stringify(out, null, 1)); await app.close()
})().catch((e) => { console.error(String(e).slice(0, 300)); console.log(JSON.stringify(globalThis.__out, null, 1)); process.exit(1) })
