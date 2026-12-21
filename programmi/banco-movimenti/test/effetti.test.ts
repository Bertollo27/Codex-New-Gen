import assert from 'node:assert/strict'
import { readdirSync } from 'node:fs'
import { join } from 'node:path'
import { test } from 'node:test'
import * as E from '../src/laboratorio/effetti.ts'
import * as PA from '../src/laboratorio/particelle.ts'
import { ErroreComune } from '../src/laboratorio/errori.ts'

const ESEMPI = join(import.meta.dirname, '..', 'esempi', 'effetti')
const base = { formato: 'effetto-ng/1', nome: 'Prova', frammento: 'void main() { gl_FragColor = vec4(1.0); }' }

test('gli effetti d\'esempio sono tutti validi e scrivono gl_FragColor', () => {
  const ff = readdirSync(ESEMPI).filter((f) => f.endsWith('.effetto.json'))
  assert.ok(ff.length >= 4)
  for (const f of ff) { const e = E.leggi(join(ESEMPI, f)); assert.ok(e.formato === 'effetto-ng/1'); assert.ok(e.parametri.uIntensita, f); assert.ok(e.ciclo > 0, f) }
})

test('valori di partenza: forma terra, 2×2 m, ciclo 3 s, somma, intensità', () => {
  const e = E.controlla(base)
  assert.equal(e.forma, 'terra'); assert.deepEqual(e.misura, [2, 2]); assert.equal(e.ciclo, 3); assert.equal(e.fusione, 'somma')
  assert.deepEqual(e.parametri.uIntensita, { valore: 1, min: 0, max: 2, nome: 'Intensità' })
})

test('casi limite: misura al minimo e al massimo, 8 parametri', () => {
  const p: Record<string, unknown> = {}
  for (let i = 0; i < 8; i++) p[`uP${i}`] = { valore: 0, min: 0, max: 1 }
  assert.equal(Object.keys(E.controlla({ ...base, misura: [0.05, 100], parametri: p }).parametri).length, 9)
  assert.throws(() => E.controlla({ ...base, parametri: { ...p, uP8: { valore: 0 } } }), (e: ErroreComune) => e.codice === 'MV-0004')
})

test('errori: formato, forma, uniforme col nome sbagliato, colore, frammento senza gl_FragColor', () => {
  for (const cattivo of [{ ...base, formato: 'x' }, { ...base, forma: 'cielo' }, { ...base, parametri: { tempo: { valore: 1 } } },
    { ...base, colori: { uC: 'rosso' } }, { ...base, frammento: 'void main(){}' }, { ...base, misura: [0, 1] },
    { ...base, colori: { uA: '#ffffff' }, parametri: { uA: { valore: 0 } } }])
    assert.throws(() => E.controlla(cattivo), (e: ErroreComune) => e.codice === 'MV-0004')
})

test('le particelle d\'esempio sono valide (scoppi o emissione, tappe in ordine)', () => {
  const ff = readdirSync(ESEMPI).filter((f) => f.endsWith('.particelle.json'))
  assert.ok(ff.length >= 4)
  for (const f of ff) {
    const p = E.leggi(join(ESEMPI, f)); assert.equal(p.formato, 'particelle-ng/1', f)
    if (p.formato === 'particelle-ng/1') assert.ok(p.emissione > 0 || p.scoppi.length > 0, f)
  }
})

test('particelle: valori di partenza, casi limite ed errori', () => {
  const p = PA.controlla({ formato: 'particelle-ng/1', nome: 'P' })
  assert.equal(p.forma.tipo, 'punto'); assert.equal(p.emissione, 20); assert.deepEqual(p.colore, ['#ffffff', '#ffffff']); assert.equal(p.fusione, 'somma')
  assert.deepEqual(PA.controlla({ formato: 'particelle-ng/1', nome: 'P', vita: 2 }).vita, [2, 2])
  const no = (x: Record<string, unknown>) => assert.throws(() => PA.controlla({ formato: 'particelle-ng/1', nome: 'P', ...x }), (e: ErroreComune) => e.codice === 'MV-0004')
  no({ emissione: 0 }); no({ forma: { tipo: 'cubo' } }); no({ colore: 'rosso' }); no({ vita: [2, 1] }); no({ coloreNelTempo: [[0, '#fff', 1]] }); no({ fusione: 'moltiplica' })
})
