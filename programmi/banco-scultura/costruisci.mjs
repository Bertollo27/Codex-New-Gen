// Costruisce il programma in dist/: processo principale (ESM), ponte (CommonJS, come vuole il sandbox di Electron),
// pagina e motore in sottofondo (un file ciascuno) e il busto d'esempio. Nessuna rete: tutto viene da node_modules.
import { build } from 'esbuild'
import { cpSync, mkdirSync, rmSync } from 'node:fs'
import { COLORI_BANCHI, scriviIcone } from '../comune/src/icona.ts'

rmSync('dist', { recursive: true, force: true }); mkdirSync('dist/pagina', { recursive: true }); mkdirSync('dist/schede', { recursive: true })
scriviIcone(COLORI_BANCHI['banco-scultura'], 'dist')   // stessa icona dei banchi, in ocra
const comune = { bundle: true, sourcemap: true, logLevel: 'warning', legalComments: 'linked' }
const nodo = { ...comune, platform: 'node', target: 'node22', external: ['electron', 'manifold-3d'] }   // manifold (WASM) resta in node_modules: l'installatore lo porta con sé
await build({ ...nodo, entryPoints: ['src/programma/principale.ts'], outfile: 'dist/principale.js', format: 'esm' })
await build({ ...nodo, entryPoints: ['src/programma/ponte.ts'], outfile: 'dist/ponte.cjs', format: 'cjs' })
await build({ ...nodo, entryPoints: ['src/programma/ponte-schede.ts'], outfile: 'dist/ponte-schede.cjs', format: 'cjs' })
const browser = { ...comune, platform: 'browser', format: 'esm', target: 'chrome130' }
await build({ ...browser, entryPoints: ['src/pagina/pagina.ts'], outfile: 'dist/pagina/pagina.js' })
await build({ ...browser, entryPoints: ['src/motore/lavoratore.ts'], outfile: 'dist/pagina/motore.js' })
for (const f of ['index.html', 'stile.css']) cpSync(`src/pagina/${f}`, `dist/pagina/${f}`)
// la striscia delle schede in cima alla finestra (un tavolo per scheda, come un browser)
await build({ ...browser, format: 'iife', entryPoints: ['src/schede/schede.ts'], outfile: 'dist/schede/schede.js' })
for (const f of ['schede.html', 'schede.css']) cpSync(`src/schede/${f}`, `dist/schede/${f}`)
cpSync('esempi', 'dist/esempi', { recursive: true })
cpSync('script', 'dist/script', { recursive: true, filter: (f) => !f.includes('__pycache__') })
