// Prova dell'avviso di chiusura nella finestra vera (Nico 22/12): node prove/non-salvato-finestra.cjs <programma> <modello> <cartella dati>
// Un pezzo registrato e la finestra chiusa subito (prima del salvataggio automatico): compare il conto degli elementi
// non salvati con «Salva tutti», «Continua senza salvare», «Annulla». Annulla = resta aperta; Salva tutti = il pezzo
// è sul disco anche se la finestra si chiude subito dopo.
const { _electron } = require('playwright')
;(async () => {
  const [dir, file, dati] = process.argv.slice(2)
  const err = [], out = {}
  const avvia = async () => {
    const app = await _electron.launch({ executablePath: dir + '/node_modules/electron/dist/electron', args: ['.', '--no-sandbox', '--use-angle=swiftshader'], cwd: dir, env: { ...process.env, BANCO_DATI: dati, BANCO_RICONOSCITORE: 'http://127.0.0.1:9' } })
    const w = await require('./pagina.cjs')(app); w.on('pageerror', e => err.push('pageerror ' + e.message))
    await w.setViewportSize({ width: 1400, height: 900 }); await w.waitForLoadState('domcontentloaded')
    await w.evaluate(() => document.querySelectorAll('#destra details, #sinistra details').forEach((d) => { d.open = true }))
    await app.evaluate(({ dialog }, f) => {
      dialog.showOpenDialog = async () => ({ canceled: false, filePaths: [f] })
      globalThis.domande = []; globalThis.risposte = []
      dialog.showMessageBoxSync = (_w, o) => { globalThis.domande.push({ message: o.message, detail: o.detail, buttons: o.buttons }); return globalThis.risposte.shift() ?? 2 }
    }, file)
    return { app, w }
  }
  const entraColore = async (w, apri) => {
    if (apri) await w.click('#bApri'); else await w.evaluate(() => document.querySelector('#elenco li').click())
    await w.waitForFunction(() => /triangoli/.test(document.getElementById('titolo').textContent), null, { timeout: 300000 })
    await w.click('[data-fase="colore"]'); await w.waitForFunction(() => document.getElementById('attesa').hidden && !/Preparo/.test(document.getElementById('infoColore').textContent), null, { timeout: 300000 })
    await w.waitForTimeout(1500)
  }
  const pennella = async (w, dy) => {
    const b = await w.locator('#vista > canvas').boundingBox(), cx = b.x + b.width / 2, cy = b.y + b.height * 0.45 + dy
    await w.click('[data-strumento="pennello"]'); await w.mouse.move(cx - 40, cy); await w.mouse.down(); for (let i = 0; i < 12; i++) await w.mouse.move(cx - 40 + i * 6, cy); await w.mouse.up()
  }
  const chiudi = (app, risposte) => app.evaluate(({ BrowserWindow }, r) => { globalThis.risposte = r; BrowserWindow.getAllWindows().find((x) => x.isVisible()).close() }, risposte)
  const pezzi = (w) => w.$$eval('#zone li input[type=text]:not([placeholder])', l => l.map(i => i.value))
  let { app, w } = await avvia()
  await entraColore(w, true)
  // 1) Annulla: la finestra resta aperta, il conto dice cosa manca
  await pennella(w, 0); await w.fill('#nomeNuovo', 'primo'); await w.click('#bRegistra'); await chiudi(app, [2])
  await w.waitForTimeout(1500)
  out.annulla = { domande: await app.evaluate(() => globalThis.domande), aperta: await app.evaluate(({ BrowserWindow }) => BrowserWindow.getAllWindows().some((x) => x.isVisible())) }
  // 2) Salva tutti: il pezzo arriva sul disco e il programma si chiude
  await app.evaluate(() => { globalThis.domande = [] })
  await pennella(w, 60); await w.fill('#nomeNuovo', 'secondo'); await w.click('#bRegistra'); await chiudi(app, [0])
  const uscito = await new Promise((r) => { app.process().on('exit', () => r(true)); setTimeout(() => r(false), 20000) })
  out.salvaTutti = { uscito }
  // 3) Niente da salvare: si chiude senza domande
  ;({ app, w } = await avvia())
  await entraColore(w, false); out.dopo = await pezzi(w)
  await w.waitForTimeout(1500); await chiudi(app, [])
  out.senzaDomande = await new Promise((r) => { app.process().on('exit', () => r(true)); setTimeout(() => r(false), 20000) })
  out.err = err; console.log(JSON.stringify(out, null, 1))
  process.exit(0)
})().catch(e => { console.error(e); process.exit(1) })
