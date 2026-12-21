// Costruisce la striscia delle schede in <dist>/schede/ (schede.html, schede.css, schede.js): da chiamare in
// costruisci.mjs del programma con il suo esbuild.
import { cpSync, mkdirSync } from 'node:fs'
import { join } from 'node:path'

type Costruttore = (o: Record<string, unknown>) => Promise<unknown>
export async function costruisciStriscia (build: Costruttore, dist: string) {
  const qui = import.meta.dirname, fuori = join(dist, 'schede')
  mkdirSync(fuori, { recursive: true })
  await build({ bundle: true, sourcemap: true, logLevel: 'warning', platform: 'browser', format: 'iife', target: 'chrome130', entryPoints: [join(qui, 'striscia.ts')], outfile: join(fuori, 'schede.js') })
  for (const f of ['schede.html', 'schede.css']) cpSync(join(qui, f), join(fuori, f))
}
