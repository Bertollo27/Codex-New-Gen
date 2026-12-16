// IL KIT COMUNE DEGLI EDITOR NON SI ACCENDE MAI TUTTO INSIEME (Nico 16/12/2026, docs/schede/kit-editor.md).
// 1. Le librerie del kit si importano solo dentro client/src/kit/: le pagine prendono i pezzi da kit/indice.ts.
// 2. I pezzi pesanti (Comandi, Regolazioni, Livelli, Disposizione, vista3d) non si importano mai «fissi»: solo
//    import() in kit/indice.ts, così ognuno diventa un file a parte che si carica la prima volta che serve.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readdirSync, readFileSync, statSync } from 'node:fs'
import { join, relative, sep } from 'node:path'
import { LIBRERIE_KIT } from './kit-librerie.ts'

const RADICE = join(import.meta.dirname, '..', 'client', 'src')
const KIT = join(RADICE, 'kit')
const PESANTI = ['Comandi', 'Regolazioni', 'Livelli', 'Disposizione', 'vista3d']
const file = (d: string): string[] => readdirSync(d).flatMap((n) => { const p = join(d, n); return statSync(p).isDirectory() ? file(p) : /\.(ts|tsx)$/.test(n) ? [p] : [] })
const fissi = (f: string) => [...readFileSync(f, 'utf8').matchAll(/^\s*(?:import|export)\s+(type\s+)?[^'"]*?from\s+['"]([^'"]+)['"]/gm)].map((m) => ({ soloTipi: !!m[1], da: m[2] }))

test('le librerie del kit si usano solo dentro client/src/kit', () => {
  const fuori = file(RADICE).filter((f) => !f.startsWith(KIT + sep))
    .flatMap((f) => fissi(f).filter((i) => LIBRERIE_KIT.includes(i.da)).map((i) => `${relative(RADICE, f)}: ${i.da}`))
  assert.deepEqual(fuori, [])
})

test('i pezzi pesanti del kit si caricano solo quando servono', () => {
  const sbagli = file(RADICE).flatMap((f) => fissi(f)
    .filter((i) => !i.soloTipi && PESANTI.some((p) => new RegExp(`/${p}\\.tsx?$`).test(i.da)))
    .map((i) => `${relative(RADICE, f)}: ${i.da}`))
  assert.deepEqual(sbagli, [])
  const indice = readFileSync(join(KIT, 'indice.ts'), 'utf8')
  for (const p of PESANTI) assert.match(indice, new RegExp(`import\\('\\./${p}\\.tsx?'\\)`), `${p} in kit/indice.ts con import()`)
})

test('ogni tema dà tutti i token del tema guida (si cambia la pelle, mai cosa c\'è)', () => {
  const css = readFileSync(join(KIT, 'temi.css'), 'utf8')
  const blocco = (sel: string) => { const i = css.indexOf(sel); assert.ok(i >= 0, sel); return css.slice(i, css.indexOf('\n}', i)) }
  const token = (b: string) => new Set([...b.matchAll(/(--t-[a-z-]+)\s*:/g)].map((m) => m[1]))
  const guida = token(blocco(':root, :root[data-tema=rpg]'))
  assert.ok(guida.size > 20)
  for (const t of ['pergamena', 'fantascienza']) assert.deepEqual([...guida].filter((k) => !token(blocco(`:root[data-tema=${t}]`)).has(k)), [], t)
  // i pezzi del kit non scrivono colori a mano: prendono la pelle dai token
  const stile = readFileSync(join(RADICE, 'stile.css'), 'utf8').split('\n').filter((r) => /^\.ng-(pannello|comandi)/.test(r))
  assert.deepEqual(stile.filter((r) => /#[0-9a-f]{3,8}\b/i.test(r)), [])
})
