// Prova delle SCHEDE (Nico 21/12: «impostazione browser in tutti i banchi»): un modello per scheda, la scheda prende
// il nome del modello, + apre una scheda con la libreria, un modello già aperto porta davanti la sua scheda, un altro
// si apre in una scheda nuova, al riavvio le schede tornano coi loro modelli, chiusa l'ultima il Banco si chiude.
// node prove/schede-finestra.cjs <programma> <modello A> <modello B> <cartella dati>
const { _electron } = require('playwright')
const paginaBanco = require('./pagina.cjs')
;(async () => {
  const [dir, fileA, fileB, dati] = process.argv.slice(2)
  const avvia = () => _electron.launch({ executablePath: dir + '/node_modules/electron/dist/electron', args: ['.', '--no-sandbox', '--use-angle=swiftshader', '--senza-aggiornare'], cwd: dir, env: { ...process.env, BANCO_DATI: dati, BANCO_RICONOSCITORE: 'http://127.0.0.1:9' } })
  const err = [], out = {}
  const segui = (p) => p.on('pageerror', (e) => err.push('pageerror ' + e.message))
  let app = await avvia()
  const striscia = await app.firstWindow(); segui(striscia)
  const nomi = async (s) => (await s.$$eval('.scheda', (l) => l.map((d) => (d.classList.contains('davanti') ? '*' : '') + d.querySelector('.nome')?.textContent)))
  const pagine = () => app.context().pages().filter((p) => p.url().startsWith('banco://app/pagina/'))
  const aspetta = async (f, ms = 60000) => { const fine = Date.now() + ms; while (!(await f())) { if (Date.now() > fine) throw new Error('tempo scaduto'); await new Promise((ok) => setTimeout(ok, 200)) } }
  let w = await paginaBanco(app); segui(w); await w.waitForLoadState('domcontentloaded')
  out.allAvvio = await nomi(striscia)
  out.colore = await striscia.evaluate(() => getComputedStyle(document.documentElement).getPropertyValue('--accento').trim())
  await app.evaluate(({ dialog }, f) => { dialog.showOpenDialog = async () => ({ canceled: false, filePaths: [f] }) }, fileA)
  await w.click('#bApri')
  await w.waitForFunction(() => /triangoli/.test(document.getElementById('titolo').textContent), null, { timeout: 120000 }).catch(async (e) => { console.error('DBG1', await w.evaluate(() => [document.getElementById('titolo').textContent, document.getElementById('avviso').textContent, document.getElementById('attesa').hidden])); throw e })
  await aspetta(async () => !(await nomi(striscia)).includes('*Libreria'))
  out.dopoApertura = await nomi(striscia)
  // + nuova scheda: libreria; il modello B entra lì (scheda vuota = qui)
  await striscia.click('#nuova'); await aspetta(() => pagine().length === 2)
  const w2 = pagine().find((p) => p !== w); segui(w2)
  await w2.waitForSelector('#bApri', { state: 'attached' })
  out.nuova = await nomi(striscia)
  await app.evaluate(({ dialog }, f) => { dialog.showOpenDialog = async () => ({ canceled: false, filePaths: [f] }) }, fileB)
  await w2.evaluate(() => document.getElementById('bApri').click()); await w2.waitForFunction(() => /triangoli/.test(document.getElementById('titolo').textContent), null, { timeout: 300000 })
  await aspetta(async () => (await nomi(striscia)).every((n) => !/Libreria/.test(n)))
  out.dueModelli = await nomi(striscia)
  // dalla libreria della scheda B si clicca A: già aperto → la sua scheda viene davanti, niente scheda nuova
  await w2.evaluate(() => [...document.querySelectorAll('#elenco li')].find((l) => !l.classList.contains('scelto')).click())
  await aspetta(async () => (await nomi(striscia))[0].startsWith('*'))
  out.giaAperto = await nomi(striscia); out.pagineDopo = pagine().length
  // tasti: Ctrl+2 porta davanti la seconda (evento vero dal processo principale: passa da before-input-event)
  await app.evaluate(({ webContents }) => { const wc = webContents.getAllWebContents().find((x) => x.getURL().includes('scheda=S1')); wc.sendInputEvent({ type: 'keyDown', keyCode: '2', modifiers: ['control'] }) }); await aspetta(async () => (await nomi(striscia))[1].startsWith('*'))
  out.ctrl2 = await nomi(striscia)
  await app.close()
  // riavvio: tornano tutte e due, coi modelli
  app = await avvia()
  const s2 = await app.firstWindow(); segui(s2)
  await aspetta(() => pagine().length === 2)
  for (const p of pagine()) { segui(p); await p.waitForFunction(() => /triangoli/.test(document.getElementById('titolo').textContent), null, { timeout: 300000 }) }
  await aspetta(async () => (await nomi(s2)).every((n) => !/Libreria/.test(n)))
  out.riavvio = await nomi(s2)
  // chiuse tutte e due dalla ✕: il Banco si chiude
  const proc = app.process(), uscito = new Promise((ok) => proc.once('exit', () => ok(true)))
  await s2.click('.scheda .x'); await aspetta(async () => (await nomi(s2)).length === 1)
  out.unaChiusa = await nomi(s2)
  await s2.click('.scheda .x').catch(() => undefined)
  out.chiuso = await Promise.race([uscito, new Promise((ok) => setTimeout(() => ok('ancora acceso dopo 10 s'), 10000))])
  out.err = err; console.log(JSON.stringify(out, null, 1)); if (out.chiuso !== true) { proc.kill(); process.exit(1) }
})().catch((e) => { console.error(e); process.exit(1) })
