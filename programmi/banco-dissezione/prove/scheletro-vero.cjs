// PROVA SUL VERO dello scheletro dalle foto (specifiche/003-scheletro-foto.md): apre il programma costruito, porta un
// modello nella libreria, calcola lo scheletro e lo confronta con uno scheletro di riferimento (quello che Nico ha
// approvato). Non gira in «npm test»: serve la finestra (xvfb su Linux) e un modello che non sta nel repository.
// Uso: node prove/scheletro-vero.cjs <file del modello> <scheletro di riferimento .json> [cartella dati]
// (Linux: xvfb-run -a node …; Playwright dev'essere installato a parte)
const { _electron } = require('playwright')
const { readFileSync, readdirSync, rmSync } = require('node:fs')
const { join, resolve } = require('node:path')

;(async () => {
  const [modello, riferimento, dati = join(require('node:os').tmpdir(), 'banco-prova-vero')] = process.argv.slice(2)
  if (!modello || !riferimento) { console.error('Uso: node prove/scheletro-vero.cjs <modello> <riferimento.json> [dati]'); process.exit(2) }
  rmSync(dati, { recursive: true, force: true })
  const cartella = resolve(__dirname, '..')
  const app = await _electron.launch({ args: ['.', '--no-sandbox', '--use-angle=swiftshader'], cwd: cartella, executablePath: require(join(cartella, 'node_modules/electron')), env: { ...process.env, BANCO_DATI: dati } })
  const w = await require('./pagina.cjs')(app); await w.waitForLoadState('domcontentloaded')
  // le voci a scomparsa dell'interfaccia (specifiche 019-020) aperte: le prove cliccano i loro pulsanti
  await w.evaluate(() => document.querySelectorAll('#destra details, #sinistra details').forEach((d) => { d.open = true }))
  await app.evaluate(({ dialog }, f) => { dialog.showOpenDialog = async () => ({ canceled: false, filePaths: [f] }) }, resolve(modello))
  await w.click('#bApri'); await w.waitForFunction(() => /triangoli/.test(document.getElementById('titolo').textContent), null, { timeout: 120000 })
  const t0 = Date.now(); await w.click('#bScheletro')
  await w.waitForFunction(() => document.getElementById('infoScheletro').textContent || !document.getElementById('avviso').hidden, null, { timeout: 600000 })
  const secondi = (Date.now() - t0) / 1000
  await app.close()
  const codice = readdirSync(join(dati, 'fascicoli'))[0]
  const sk = JSON.parse(readFileSync(join(dati, 'fascicoli', codice, 'analisi', 'scheletro_foto.json'), 'utf8')).dati.punti
  const rif = JSON.parse(readFileSync(riferimento, 'utf8')).punti
  const cm = Object.fromEntries(Object.keys(sk).filter((k) => rif[k]).map((k) => [k, +(Math.hypot(...sk[k].xyz.map((v, i) => v - rif[k].xyz[i])) * 100).toFixed(1)]))
  const media = (o) => +(Object.values(o).reduce((a, b) => a + b, 0) / Object.values(o).length).toFixed(1)
  const ritoccati = Object.fromEntries(Object.entries(cm).filter(([k]) => rif[k].ritoccato))
  console.log(JSON.stringify({ secondi, punti: Object.keys(sk).length, errore_cm: cm, media_cm: media(cm), media_sui_ritoccati_cm: media(ritoccati) }, null, 1))
})().catch((e) => { console.error(e); process.exit(1) })
