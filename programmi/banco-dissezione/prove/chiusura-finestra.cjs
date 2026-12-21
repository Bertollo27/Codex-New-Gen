// Prova di due difetti trovati sul pc2 il 21/12 (node prove/chiusura-finestra.cjs <programma> <modello> <cartella dati> <rif>):
// con una bambola già nel Banco, aprendo un modello nuovo la catena mostra subito «Bambola di riferimento» fatta;
// chiudendo la finestra il programma si chiude davvero (l'officina nascosta non lo tiene acceso).
const { _electron } = require('playwright')
const fs = require('fs'), path = require('path')
;(async () => {
  const [dir, file, dati, rif] = process.argv.slice(2)
  fs.mkdirSync(path.join(dati, 'riferimenti'), { recursive: true }); fs.copyFileSync(rif, path.join(dati, 'riferimenti', 'RIF-0001-v1.json'))
  const app = await _electron.launch({ executablePath: dir + '/node_modules/electron/dist/electron', args: ['.', '--no-sandbox', '--use-angle=swiftshader'], cwd: dir, env: { ...process.env, BANCO_DATI: dati, BANCO_RICONOSCITORE: 'http://127.0.0.1:9' } })
  const err = [], out = {}
  const w = await require('./pagina.cjs')(app); w.on('pageerror', e => err.push('pageerror ' + e.message))
  await w.waitForLoadState('domcontentloaded')
  // le voci a scomparsa dell'interfaccia (specifiche 019-020) aperte: le prove cliccano i loro pulsanti
  await w.evaluate(() => document.querySelectorAll('#destra details, #sinistra details').forEach((d) => { d.open = true }))
  await app.evaluate(({ dialog }, f) => { dialog.showOpenDialog = async () => ({ canceled: false, filePaths: [f] }) }, file)
  await w.click('#bApri'); await w.waitForFunction(() => /triangoli/.test(document.getElementById('titolo').textContent), null, { timeout: 300000 })
  await w.waitForTimeout(4000)
  out.catena = (await w.textContent('#catena')).match(/.Bambola di riferimento/)?.[0]
  const proc = app.process(), t0 = Date.now()
  const uscito = new Promise((ok) => proc.once('exit', () => ok(Date.now() - t0)))
  await w.close()
  out.uscitoMs = await Promise.race([uscito, new Promise((ok) => setTimeout(() => ok('ancora acceso dopo 10 s'), 10000))])
  out.err = err; console.log(JSON.stringify(out, null, 1)); if (typeof out.uscitoMs !== 'number') { proc.kill(); process.exit(1) }
})().catch(e => { console.error(e); process.exit(1) })
