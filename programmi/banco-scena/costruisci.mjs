// Costruisce il programma in dist/: processo principale (ESM), ponti (CommonJS, come vuole il sandbox di Electron),
// la striscia delle schede (base comune) e la pagina. Nessuna rete: tutto viene da node_modules.
import { build } from 'esbuild'
import { cpSync, mkdirSync, rmSync } from 'node:fs'
import { scriviIcone } from '../comune/src/icona.ts'
import { costruisciStriscia } from '../comune/src/pagina/striscia/costruisci.ts'

const COLORE = '#8a5a2b'   // legno (stesso valore di src/programma/principale.ts)
rmSync('dist', { recursive: true, force: true }); mkdirSync('dist/pagina', { recursive: true })
scriviIcone(COLORE, 'dist')   // stessa icona dei banchi, color legno
const comune = { bundle: true, sourcemap: true, logLevel: 'warning', legalComments: 'linked' }
const nodo = { ...comune, platform: 'node', target: 'node22', external: ['electron'] }
await build({ ...nodo, entryPoints: ['src/programma/principale.ts'], outfile: 'dist/principale.js', format: 'esm' })
await build({ ...nodo, entryPoints: ['src/programma/ponte.ts'], outfile: 'dist/ponte.cjs', format: 'cjs' })
await build({ ...nodo, entryPoints: ['src/programma/ponte-schede.ts'], outfile: 'dist/ponte-schede.cjs', format: 'cjs' })
await costruisciStriscia(build, 'dist')
await build({ ...comune, platform: 'browser', format: 'esm', target: 'chrome130', entryPoints: ['src/pagina/pagina.ts'], outfile: 'dist/pagina/pagina.js' })
for (const f of ['index.html', 'stile.css']) cpSync(`src/pagina/${f}`, `dist/pagina/${f}`)
cpSync('scena-di-partenza', 'dist/scena-di-partenza', { recursive: true })   // mostrata alla primissima apertura
