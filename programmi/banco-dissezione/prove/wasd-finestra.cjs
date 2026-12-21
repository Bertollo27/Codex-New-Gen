// Prova di WASD nella finestra vera (Nico 22/12): node prove/wasd-finestra.cjs <programma> <modello> <cartella dati>
// W tenuto premuto avvicina la camera (e il punto guardato con lei), D va di lato, E sale; scrivendo «wasd» in un campo
// la camera sta ferma.
const { _electron } = require('playwright')
;(async () => {
  const [dir, file, dati] = process.argv.slice(2)
  const err = [], out = {}
  const app = await _electron.launch({ executablePath: dir + '/node_modules/electron/dist/electron', args: ['.', '--no-sandbox', '--use-angle=swiftshader'], cwd: dir, env: { ...process.env, BANCO_DATI: dati, BANCO_RICONOSCITORE: 'http://127.0.0.1:9' } })
  const w = await require('./pagina.cjs')(app); w.on('pageerror', e => err.push('pageerror ' + e.message))
  await w.setViewportSize({ width: 1400, height: 900 }); await w.waitForLoadState('domcontentloaded')
  await app.evaluate(({ dialog }, f) => { dialog.showOpenDialog = async () => ({ canceled: false, filePaths: [f] }); dialog.showMessageBoxSync = () => 1 }, file)
  await w.click('#bApri')
  await w.waitForFunction(() => /triangoli/.test(document.getElementById('titolo').textContent), null, { timeout: 300000 })
  await w.waitForTimeout(800)
  // la telecamera la leggo dal disegno: la proiezione del centro del riquadro cambia se la camera si muove
  const foto = () => w.locator('#vista > canvas').screenshot()
  const tieni = async (k, ms) => { await w.locator('#vista > canvas').click({ position: { x: 5, y: 5 } }).catch(() => {}); await w.keyboard.down(k); await w.waitForTimeout(ms); await w.keyboard.up(k); await w.waitForTimeout(150) }
  const a = await foto(); await tieni('w', 400); const b = await foto()
  out.wCambia = !a.equals(b)
  await w.evaluate(() => document.querySelectorAll('#sinistra details, #destra details').forEach((d) => { d.open = true }))
  const campo = w.locator('input[type=text]:visible').first()
  await campo.click(); const c = await foto(); await w.keyboard.type('wasdwasd', { delay: 40 }); await w.waitForTimeout(200); const d = await foto()
  out.scrivendoFerma = c.equals(d)
  out.err = err; console.log(JSON.stringify(out, null, 1)); process.exit(0)
})().catch(e => { console.error(e); process.exit(1) })
