// Prova nella finestra vera: la scena si apre, i pezzi arrivano, il lusso cambia la scena, «Nuovo seme» cambia il seme.
// Foto in <dati>/../scena-N.png. Col motore finto delle prove o con quello vero (SCENA_PYTHON e SCENA_MOTORE).
// node prove/finestra.cjs <cartella dati> [python] [cartella del motore]
const { _electron } = require('playwright')
;(async () => {
  const [dati, python, motore] = process.argv.slice(2)
  const dir = require('node:path').resolve(__dirname, '..')
  const env = { ...process.env, SCENA_DATI: dati, ...(python ? { SCENA_PYTHON: python } : {}), ...(motore ? { SCENA_MOTORE: motore } : {}) }
  const app = await _electron.launch({ executablePath: dir + '/node_modules/electron/dist/electron', args: ['.', '--no-sandbox', '--use-angle=swiftshader', '--senza-aggiornare'], cwd: dir, env })
  const err = [], out = {}
  let w
  for (let i = 0; i < 300 && !w; i++) { w = app.context().pages().find((x) => x.url().includes('pagina/index.html')); if (!w) await new Promise((ok) => setTimeout(ok, 200)) }
  w.on('console', (m) => { if (m.type() === 'error') err.push(m.text().slice(0, 300)) }); w.on('pageerror', (e) => err.push('pageerror ' + e.message))
  await app.evaluate(({ BrowserWindow }) => { for (const b of BrowserWindow.getAllWindows()) b.setSize(1600, 900) })
  const foto = (n) => w.screenshot({ path: `${dati}/../scena-${n}.png` })
  const pronta = async (ms = 600000) => { await w.waitForFunction(() => !document.getElementById('stato').classList.contains('lavora') && document.getElementById('vuoto').hidden, null, { timeout: ms }); await w.waitForTimeout(1500) }
  const t0 = Date.now(); await pronta(); out.prima_s = (Date.now() - t0) / 1000
  out.seme1 = await w.textContent('#seme'); await foto(1)
  // lusso al massimo
  const t1 = Date.now()
  await w.evaluate(() => { const r = document.querySelector('input[data-id=lusso]'); r.value = r.max; r.dispatchEvent(new Event('input')); r.dispatchEvent(new Event('change')) })
  await w.waitForFunction(() => document.getElementById('stato').classList.contains('lavora') || document.getElementById('stato').textContent === '', null, { timeout: 5000 }).catch(() => {})
  await pronta(); out.lusso_s = (Date.now() - t1) / 1000; out.scrittaLusso = await w.textContent('.cursore output'); await foto(2)
  // nuovo seme
  const t2 = Date.now(); await w.click('#bSeme'); await w.waitForTimeout(300); await pronta(); out.seme_s = (Date.now() - t2) / 1000
  out.seme2 = await w.textContent('#seme'); await foto(3)
  out.avviso = await w.evaluate(() => document.getElementById('avviso').hidden ? '' : document.getElementById('avviso').textContent)
  out.err = err
  console.log(JSON.stringify(out, null, 1))
  await app.close()
})().catch((e) => { console.error(e); process.exit(1) })
