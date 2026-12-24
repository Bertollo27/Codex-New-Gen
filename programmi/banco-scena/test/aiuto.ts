// Aiuti delle prove: una cartella dati nuova per ogni prova e un MOTORE FINTO (uno script Node che risponde come la
// catena della libreria di regole: una riga {"evento":…} per pezzo, glb veri, poi la fine).
import { mkdtempSync, mkdirSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import type { Motore } from '../src/laboratorio/motore.ts'
import type { Contesto, Notizia } from '../src/laboratorio/regia.ts'

export const GLB_FINTO = 'Z2xURgIAAAAAAAAA'   // non serve valido: il banco non apre i glb, li passa alla pagina

/** comportamento: 'ok' | 'lento' (aspetta prima della fine) | 'rotto' (esce con errore) | 'muto' (nessun pezzo) */
export function motoreFinto (comportamento = 'ok'): { motore: Motore; codice: string } {
  const codice = mkdtempSync(join(tmpdir(), 'motore-'))
  writeFileSync(join(codice, 'finto.mjs'), `
import { mkdirSync, writeFileSync, existsSync, appendFileSync } from 'node:fs'
import { join } from 'node:path'
const [r, out] = process.argv.slice(2); const R = JSON.parse(r)
appendFileSync(join(${JSON.stringify(codice)}, 'chiamate.txt'), r + '\\n')
writeFileSync(join(${JSON.stringify(codice)}, 'ambiente.json'), JSON.stringify({ banco: process.env.MOTORE_BANCO, cache: process.env.MOTORE_CACHE }))
console.log('Blender 5.3 (registro qualunque)')
if (${JSON.stringify(comportamento)} === 'rotto') { console.error('Traceback: niente bpy'); process.exit(3) }
if (${JSON.stringify(comportamento)} === 'muto') process.exit(0)
mkdirSync(join(out, 'pezzi'), { recursive: true })
const pezzi = [['stanza', 1], ['tavolo', 2], ['sedia', 3]]
for (const [nome, n] of pezzi) {
  const f = join(out, 'pezzi', String(n).padStart(2, '0') + '-' + nome + '.glb')
  const riusata = n === 1 && existsSync(f)
  if (!riusata) writeFileSync(f, 'glb ' + nome + ' lusso ' + R.lusso)
  console.log(JSON.stringify({ evento: 'pezzo', glb: f, nome, n, riusata }))
}
if (R.lusso === 1) console.log(JSON.stringify({ evento: 'avviso', testo: 'Mobili compenetrati: sedia 3 e tavolo' }))
if (${JSON.stringify(comportamento)} === 'lento') await new Promise((ok) => setTimeout(ok, 3000))
writeFileSync(join(out, 'scena.json'), r)
process.stdout.write(JSON.stringify({ evento: 'fine', json: join(out, 'scena.json') }))
`)
  return { motore: { python: process.execPath, codice, script: 'finto.mjs' }, codice }
}

export function contesto (m: Motore): Contesto {
  const d = mkdtempSync(join(tmpdir(), 'scena-'))
  return { dati: join(d, 'dati'), motore: () => m, adesso: () => '2026-12-24T18:00:00Z' }
}

/** Raccoglie le notizie finché arriva la fine (o un errore) della scheda. */
export function aspettaFine (n: Notizia[], chiave = 'angolo', ms = 10000): Promise<Notizia> {
  return new Promise((ok, no) => {
    const t0 = Date.now()
    const giro = () => {
      const f = n.find((x) => x.chiave === chiave && (x.tipo === 'fine' || x.tipo === 'errore'))
      if (f) ok(f); else if (Date.now() - t0 > ms) no(new Error('nessuna fine')); else setTimeout(giro, 20)
    }
    giro()
  })
}
export { mkdirSync, writeFileSync }
