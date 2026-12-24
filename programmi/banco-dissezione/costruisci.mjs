// Costruisce il programma in dist/: processo principale (ESM), ponti (CommonJS, come vuole il sandbox di Electron),
// pagina e officina (un file ciascuna), più i file grandi dell'officina (wasm di MediaPipe e modello delle pose, da
// risorse/: «npm run risorse» li scarica). Nessuna rete qui: tutto viene da node_modules e risorse/ con versioni fissate.
import { build } from 'esbuild'
import { cpSync, existsSync, mkdirSync, readFileSync, rmSync } from 'node:fs'
import { COLORI_BANCHI, scriviIcone } from '../comune/src/icona.ts'
import { costruisciStriscia } from '../comune/src/pagina/striscia/costruisci.ts'

rmSync('dist', { recursive: true, force: true }); mkdirSync('dist/pagina', { recursive: true }); mkdirSync('dist/officina/wasm', { recursive: true })
const comune = { bundle: true, sourcemap: true, logLevel: 'warning', legalComments: 'linked' }
const nodo = { ...comune, platform: 'node', target: 'node22', external: ['electron'] }
await build({ ...nodo, entryPoints: ['src/programma/principale.ts'], outfile: 'dist/principale.js', format: 'esm' })
await build({ ...nodo, entryPoints: ['src/programma/ponte.ts'], outfile: 'dist/ponte.cjs', format: 'cjs' })
await build({ ...nodo, entryPoints: ['src/officina/ponte.ts'], outfile: 'dist/ponte-officina.cjs', format: 'cjs' })
await build({ ...nodo, entryPoints: ['src/programma/ponte-schede.ts'], outfile: 'dist/ponte-schede.cjs', format: 'cjs' })
await costruisciStriscia(build, 'dist')   // la striscia delle schede (base comune), un modello per scheda
const browser = { ...comune, platform: 'browser', format: 'esm', target: 'chrome130' }
await build({ ...browser, entryPoints: ['src/pagina/pagina.ts'], outfile: 'dist/pagina/pagina.js' })
await build({ ...browser, entryPoints: ['src/officina/officina.ts'], outfile: 'dist/officina/officina.js' })
for (const f of ['index.html', 'stile.css']) cpSync(`src/pagina/${f}`, `dist/pagina/${f}`)
cpSync('src/officina/index.html', 'dist/officina/index.html')
cpSync('regole', 'dist/pagina/regole', { recursive: true })   // le regole regolabili (micropezzi…)
cpSync('corpi', 'dist/pagina/corpi', { recursive: true, filter: (f) => !/\.(py|md)$/.test(f) })   // la pelle anatomica (CC0)
for (const f of ['vision_wasm_internal.js', 'vision_wasm_internal.wasm']) cpSync(`node_modules/@mediapipe/tasks-vision/wasm/${f}`, `dist/officina/wasm/${f}`)
for (const { nome } of JSON.parse(readFileSync('risorse.json', 'utf8')).file) {
  if (!existsSync(`risorse/${nome}`)) throw new Error(`Manca risorse/${nome}: lancia prima «npm run risorse»`)
  cpSync(`risorse/${nome}`, `dist/officina/${nome}`)
}
// l'icona dei banchi col colore del Banco di Dissezione (electron-builder la prende da dist/icona.ico)
scriviIcone(COLORI_BANCHI['banco-dissezione'], 'dist')
