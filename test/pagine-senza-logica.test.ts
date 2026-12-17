// METODO DI NICO (13/12/2026): le PAGINE (client/src, fuori da simulazioni/) mostrano e mandano azioni, niente altro.
// I processi provvisori stanno nelle SIMULAZIONI (client/src/simulazioni/), quelli definitivi nel BACK (server/azioni/).
// Le pagine non toccano né le une né l'altro: passano solo da client/src/server.ts. Un'azione approvata vive nel back
// e la sua simulazione sparisce: mai le due insieme.

import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readdirSync, readFileSync, statSync } from 'node:fs'
import { join, relative, resolve, dirname, sep } from 'node:path'
import { catalogo } from '../server/azioni/indice.ts'
import { catalogoSimulato } from '../client/src/simulazioni/indice.ts'
import { LIBRERIE_KIT } from './kit-librerie.ts'

const RADICE = join(import.meta.dirname, '..', 'client', 'src')
const SIMULAZIONI = join(RADICE, 'simulazioni')
const PONTE = join(RADICE, 'server.ts')
const CONDIVISO = join(import.meta.dirname, '..', 'condiviso')
// Forme provvisorie dei distretti (regola CA11, Nico 17/12/2026): moduli/<distretto>/forme/, solo «import type».
const MODULI = join(import.meta.dirname, '..', 'moduli')
const eForma = (vero: string) => vero.startsWith(MODULI + sep) && relative(MODULI, vero).split(sep)[1] === 'forme'
// opensheetmusicdisplay (BSD-3): disegna le partiture MusicXML, un rigo per strumento (Nico 15/12: la partitura è la base dell'ambiente musicale)
const LIBRERIE_AMMESSE = new Set(['react', 'react-dom', 'react-dom/client', 'react/jsx-runtime', 'opensheetmusicdisplay', ...LIBRERIE_KIT])

function file(d: string): string[] {
  return readdirSync(d).flatMap((n) => { const p = join(d, n); return statSync(p).isDirectory() ? file(p) : /\.(ts|tsx)$/.test(n) ? [p] : [] })
}
const importi = (f: string) => [...readFileSync(f, 'utf8').matchAll(/^\s*import\s+(type\s+)?[^'"]*?from\s+['"]([^'"]+)['"]/gm)].map((m) => ({ soloTipi: !!m[1], da: m[2] }))

test('le pagine importano solo pagine, librerie di disegno e tipi condivisi (il ponte anche le simulazioni)', () => {
  const sbagli: string[] = []
  for (const f of file(RADICE).filter((f) => !f.startsWith(SIMULAZIONI + sep))) {
    const dove = relative(RADICE, f)
    for (const { soloTipi, da } of importi(f)) {
      if (!da.startsWith('.')) { if (!LIBRERIE_AMMESSE.has(da)) sbagli.push(`${dove}: libreria non ammessa nelle pagine (${da}); se serve, va aggiunta qui con un perché`); continue }
      const vero = resolve(dirname(f), da)
      if (vero.startsWith(SIMULAZIONI + sep)) { if (f !== PONTE) sbagli.push(`${dove}: una pagina non usa le simulazioni, chiede l'azione da server.ts (${da})`); continue }
      if (vero.startsWith(RADICE + sep)) continue
      if (vero.startsWith(CONDIVISO + sep)) { if (!soloTipi) sbagli.push(`${dove}: da condiviso/ solo «import type» (${da})`); continue }
      if (eForma(vero)) { if (!soloTipi) sbagli.push(`${dove}: dalle forme dei distretti solo «import type» (${da})`); continue }
      sbagli.push(`${dove}: importa da fuori dell'interfaccia (${da})`)
    }
  }
  assert.deepEqual(sbagli, [])
})

test('le simulazioni non usano pagine né librerie di disegno', () => {
  const sbagli: string[] = []
  for (const f of file(SIMULAZIONI)) {
    for (const { soloTipi, da } of importi(f)) {
      const vero = da.startsWith('.') ? resolve(dirname(f), da) : ''
      if (vero.startsWith(SIMULAZIONI + sep) || ((vero.startsWith(CONDIVISO + sep) || eForma(vero)) && soloTipi)) continue
      sbagli.push(`${relative(RADICE, f)}: ${da}`)
    }
  }
  assert.deepEqual(sbagli, [])
})

test('si parla col server solo da client/src/server.ts', () => {
  const sbagli = file(RADICE).filter((f) => f !== PONTE && /\bfetch\s*\(|XMLHttpRequest|WebSocket/.test(readFileSync(f, 'utf8'))).map((f) => relative(RADICE, f))
  assert.deepEqual(sbagli, [])
})

test("un'azione passata al back non ha più la sua simulazione", () => {
  const vere = new Set(catalogo().map((a) => a.nome))
  assert.deepEqual(catalogoSimulato().filter((s) => vere.has(s.nome)).map((s) => s.nome), [])
})

test('la legenda delle icone è un dato unico del back: codici fissi, nessun doppione', async () => {
  const { esegui } = await import('../server/azioni/indice.ts')
  const l = esegui({ dati: '' }, 'legenda.leggi', null) as { id: string; codice: string; svg: string; matrioska: boolean }[]
  assert.equal(l.length, 55)
  assert.equal(new Set(l.map((i) => i.codice)).size, l.length, 'una cosa = un\'icona: niente codici doppi')
  assert.equal(new Set(l.map((i) => i.id)).size, l.length)
  assert.ok(l.every((i) => /^gi-\d{4}$/.test(i.codice) && i.svg.startsWith('<')))
})

test('le pagine e le simulazioni usano solo icone della legenda', async () => {
  const { esegui } = await import('../server/azioni/indice.ts')
  const codici = new Set((esegui({ dati: '' }, 'legenda.leggi', null) as { codice: string }[]).map((i) => i.codice))
  const fuori = file(RADICE).flatMap((f) => [...readFileSync(f, 'utf8').matchAll(/gi-\d{4}/g)].map((m) => m[0]).filter((c) => !codici.has(c)).map((c) => `${relative(RADICE, f)}: ${c}`))
  assert.deepEqual(fuori, [])
})
