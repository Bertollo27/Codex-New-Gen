// Costruisce il programma in dist/: processo principale (ESM), ponti (CommonJS, come vuole il sandbox di Electron),
// la striscia delle schede (base comune), la pagina e gli effetti d'esempio. Nessuna rete: tutto viene da node_modules.
import { build } from 'esbuild'
import { cpSync, mkdirSync, rmSync } from 'node:fs'
import { COLORI_BANCHI, scriviIcone } from '../comune/src/icona.ts'
import { costruisciStriscia } from '../comune/src/pagina/striscia/costruisci.ts'

rmSync('dist', { recursive: true, force: true }); mkdirSync('dist/pagina', { recursive: true })
scriviIcone(COLORI_BANCHI['banco-movimenti'], 'dist')   // stessa icona dei banchi, in viola
const comune = { bundle: true, sourcemap: true, logLevel: 'warning', legalComments: 'linked' }
const nodo = { ...comune, platform: 'node', target: 'node22', external: ['electron'] }
await build({ ...nodo, entryPoints: ['src/programma/principale.ts'], outfile: 'dist/principale.js', format: 'esm' })
await build({ ...nodo, entryPoints: ['src/programma/ponte.ts'], outfile: 'dist/ponte.cjs', format: 'cjs' })
await build({ ...nodo, entryPoints: ['src/programma/ponte-schede.ts'], outfile: 'dist/ponte-schede.cjs', format: 'cjs' })
await costruisciStriscia(build, 'dist')
await build({ ...comune, platform: 'browser', format: 'esm', target: 'chrome130', entryPoints: ['src/pagina/pagina.ts'], outfile: 'dist/pagina/pagina.js' })
for (const f of ['index.html', 'stile.css']) cpSync(`src/pagina/${f}`, `dist/pagina/${f}`)
cpSync('esempi', 'dist/esempi', { recursive: true })
