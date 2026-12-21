// Costruisce il programma in dist/: processo principale (ESM), ponte (CommonJS, come vuole il sandbox di Electron) e
// pagina (un solo file). Nessuna rete: tutto viene da node_modules con versioni fissate.
import { build } from 'esbuild'
import { cpSync, mkdirSync, rmSync } from 'node:fs'
import { COLORI_BANCHI, scriviIcone } from '../comune/src/icona.ts'
import { costruisciStriscia } from '../comune/src/pagina/striscia/costruisci.ts'

rmSync('dist', { recursive: true, force: true }); mkdirSync('dist/pagina', { recursive: true })
// l'icona dei banchi col colore della Bottega, blu (electron-builder la prende da dist/icona.ico)
scriviIcone(COLORI_BANCHI['bottega-pittura'], 'dist')
const comune = { bundle: true, sourcemap: true, logLevel: 'warning', legalComments: 'linked' }
await build({ ...comune, entryPoints: ['src/programma/principale.ts'], outfile: 'dist/principale.js', platform: 'node', format: 'esm', target: 'node22', external: ['electron'] })
await build({ ...comune, entryPoints: ['src/programma/ponte.ts'], outfile: 'dist/ponte.cjs', platform: 'node', format: 'cjs', target: 'node22', external: ['electron'] })
await build({ ...comune, entryPoints: ['src/programma/ponte-schede.ts'], outfile: 'dist/ponte-schede.cjs', platform: 'node', format: 'cjs', target: 'node22', external: ['electron'] })
await costruisciStriscia(build, 'dist')   // la striscia delle schede (base comune)
await build({ ...comune, entryPoints: ['src/pagina/pagina.ts'], outfile: 'dist/pagina/pagina.js', platform: 'browser', format: 'esm', target: 'chrome130' })
for (const f of ['index.html', 'stile.css']) cpSync(`src/pagina/${f}`, `dist/pagina/${f}`)
