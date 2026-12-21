// Prova dell'avviso di chiusura e delle copie datate nella finestra vera (Nico 22/12):
// xvfb-run -a node prove/non-salvato-finestra.cjs <programma> <pacchetto> <cartella dati vuota>
// Un ritocco ai cursori non salvato come profilo e la finestra chiusa: compare il conto con «Salva tutti»,
// «Continua senza salvare», «Annulla». Annulla = resta aperta; Salva tutti = il ritocco diventa un profilo datato.
// Alla chiusura nasce una copia datata dei dati; senza niente da salvare si chiude senza domande.
const { _electron } = require('playwright')
const { readdirSync, readFileSync, existsSync } = require('node:fs')
;(async () => {
  const [dir, pacchetto, dati] = process.argv.slice(2)
  const err = [], out = globalThis.__out = {}
  const avvia = async () => {
    const app = await _electron.launch({ executablePath: dir + '/node_modules/electron/dist/electron', args: ['.', '--no-sandbox', '--senza-aggiornare'], cwd: dir, env: { ...process.env, BOTTEGA_DATI: dati } })
    await app.firstWindow(); let w
    for (let i = 0; i < 100 && !w; i++) { w = app.context().pages().find((p) => p.url().includes('scheda=bottega')); if (!w) await new Promise((r) => setTimeout(r, 200)) }
    w.on('pageerror', (e) => err.push('pageerror ' + e.message)); await w.waitForLoadState('domcontentloaded')
    await app.evaluate(({ dialog }, f) => {
      dialog.showOpenDialog = async () => ({ canceled: false, filePaths: [f] })
      globalThis.domande = []; globalThis.risposte = []
      dialog.showMessageBoxSync = (_w, o) => { globalThis.domande.push({ message: o.message, detail: o.detail, buttons: o.buttons }); return globalThis.risposte.shift() ?? 2 }
    }, pacchetto)
    return { app, w }
  }
  const chiudi = (app, risposte) => app.evaluate(({ BrowserWindow }, r) => { globalThis.risposte = r; BrowserWindow.getAllWindows()[0].close() }, risposte)
  const uscita = (app) => new Promise((r) => { app.process().on('exit', () => r(true)); setTimeout(() => r(false), 20000) })
  let { app, w } = await avvia()
  await w.click('#bAggiungi'); await w.waitForSelector('main details input[type=range]', { state: 'attached' })
  // un ritocco a un cursore (la voce di un blocco chiuso: si apre il blocco e si cambia il valore)
  await w.evaluate(() => { const d = document.querySelector('main details details'); d.open = true; const c = d.querySelector('input[type=range]'); c.value = String(Number(c.min) + Number(c.step)); c.dispatchEvent(new Event('change')) })
  await w.waitForTimeout(800)
  // 1) Annulla: resta aperta, il conto dice il ritocco
  await chiudi(app, [2]); await w.waitForTimeout(1500)
  out.annulla = { domande: await app.evaluate(() => globalThis.domande), aperta: await app.evaluate(({ BrowserWindow }) => BrowserWindow.getAllWindows().length > 0) }
  // 2) Salva tutti: il ritocco diventa un profilo e il programma si chiude, con la copia datata
  await app.evaluate(() => { globalThis.domande = [] })
  const fine = uscita(app); await chiudi(app, [0]); out.salvaTutti = { uscito: await fine }
  const p = JSON.parse(readFileSync(dati + '/profili/STL-0002.json', 'utf8'))
  out.profiloSalvato = Object.keys(p.profili)
  out.copieDatate = existsSync(dati + '/copie-datate') ? readdirSync(dati + '/copie-datate') : []
  // 3) Niente da salvare: si chiude senza domande
  ;({ app, w } = await avvia())
  await w.waitForTimeout(1500)
  const fine2 = uscita(app); await chiudi(app, []); out.senzaDomande = await fine2
  out.err = err; console.log(JSON.stringify(out, null, 1)); process.exit(0)
})().catch((e) => { console.error(String(e).slice(0, 300)); console.log(JSON.stringify(globalThis.__out, null, 1)); process.exit(1) })
