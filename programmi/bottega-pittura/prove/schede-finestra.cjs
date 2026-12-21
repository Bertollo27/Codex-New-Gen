// Prova delle SCHEDE (Nico 21/12: «impostazione browser in tutti i banchi»): la Bottega in una scheda, uno stile aperto
// in una scheda sua col suo nome, una modifica in una scheda si vede nell'altra, al riavvio le schede tornano.
// xvfb-run -a node prove/schede-finestra.cjs <programma> <pacchetto> <cartella dati vuota>
const { _electron } = require('playwright')
;(async () => {
  const [dir, pacchetto, dati] = process.argv.slice(2)
  const err = [], out = globalThis.__out = {}
  const avvia = () => _electron.launch({ executablePath: dir + '/node_modules/electron/dist/electron', args: ['.', '--no-sandbox', '--senza-aggiornare'], cwd: dir, env: { ...process.env, BOTTEGA_DATI: dati } })
  const aspetta = async (f, ms = 20000) => { const fine = Date.now() + ms; let x; while (!(x = await f())) { if (Date.now() > fine) throw new Error('tempo scaduto'); await new Promise((ok) => setTimeout(ok, 200)) } return x }
  const nomi = (s) => s.$$eval('.scheda', (l) => l.map((d) => (d.classList.contains('davanti') ? '*' : '') + d.querySelector('.nome')?.textContent))
  const pagina = (app, k) => aspetta(() => app.context().pages().find((p) => p.url().includes('scheda=' + k)))
  let app = await avvia(); let striscia = await app.firstWindow()
  let w = await pagina(app, 'bottega'); w.on('pageerror', (e) => err.push(e.message)); await w.waitForLoadState('domcontentloaded')
  out.avvio = await aspetta(async () => { const n = await nomi(striscia); return n.length ? n : null })
  out.colore = await striscia.evaluate(() => getComputedStyle(document.documentElement).getPropertyValue('--accento').trim())
  await app.evaluate(({ dialog }, f) => { dialog.showOpenDialog = async () => ({ canceled: false, filePaths: [f] }) }, pacchetto)
  await w.click('#bAggiungi'); await w.waitForSelector('text=Apri in una scheda')
  await w.click('text=Apri in una scheda')
  const s2 = await pagina(app, 'STL-0002'); s2.on('pageerror', (e) => err.push(e.message))
  await s2.waitForSelector('main h1')
  out.dueSchede = await aspetta(async () => { const n = await nomi(striscia); return n.length === 2 && n[1].startsWith('*') ? n : null })
  out.solaSenzaColonna = await s2.evaluate(() => getComputedStyle(document.getElementById('sinistra')).display)
  // si toglie lo stile dalla sua scheda: la scheda della Bottega lo vede tolto senza ricaricare a mano
  await s2.click('text=Togli dalla bottega')
  out.bottegaVede = await aspetta(() => w.evaluate(() => document.querySelector('#stili li .stato')?.textContent === 'tolto' ? document.querySelector('#stili li').textContent : null))
  out.annullaNellaBottega = await w.textContent('#bAnnulla')
  await app.close()
  app = await avvia(); striscia = await app.firstWindow()
  await pagina(app, 'STL-0002')
  out.riavvio = await aspetta(async () => { const n = await nomi(striscia); return n.length === 2 ? n : null })
  out.err = err; console.log(JSON.stringify(out, null, 1)); await app.close()
})().catch((e) => { console.error(String(e).slice(0, 300)); console.log(JSON.stringify(globalThis.__out, null, 1)); process.exit(1) })
