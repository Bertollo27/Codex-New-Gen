// Prove del taglio nel solco (specifica 022): il taglio minimo fra due semi cade nel solco, non a metà strada; la catena
// dopo la scansione corregge la proposta e segna «da guardare» i pezzi tagliati fuori da un solco.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { byteInTesto, testoInByte } from '../src/colore/bitset.ts'
import { pezziDaProposta, propostaValida } from '../src/colore/proposta.ts'
import { catenaNelSolco, tagliaInScatola, tagliaNelSolco, taglioAutomaticoAcceso } from '../src/colore/solco.ts'
import { salda } from '../src/colore/superficie.ts'

/** Un tubo alto 1 m con una strozzatura (il solco) a quota «gola»; con gola = null il tubo è liscio. */
function tubo (gola: number | null, giri = 48, piani = 100) {
  const r = (z: number) => 0.2 - (gola === null ? 0 : 0.06 * Math.exp(-(((z - gola) / 0.015) ** 2)))
  const p = (i: number, k: number) => { const a = (i % giri) / giri * Math.PI * 2, z = k / piani; return [Math.cos(a) * r(z), Math.sin(a) * r(z), z] }
  const tri: number[] = [], z: number[] = []
  for (let k = 0; k < piani; k++) for (let i = 0; i < giri; i++) {
    const a = p(i, k), b = p(i + 1, k), c = p(i + 1, k + 1), d = p(i, k + 1)
    tri.push(...a, ...b, ...c, ...a, ...c, ...d); z.push((k + 0.5) / piani, (k + 0.5) / piani)
  }
  return { s: salda(Float32Array.from(tri)), z }
}

test('il taglio cade nel solco, non a metà fra i semi, e il solco del bordo è alto', () => {
  const { s, z } = tubo(0.7), tutti = z.map((_, t) => t)
  const dentro = Uint8Array.from(z.map((q) => (q < 0.1 ? 1 : 0))), fuori = Uint8Array.from(z.map((q) => (q > 0.9 ? 1 : 0)))
  const x = tagliaNelSolco(s, tutti, dentro, fuori)
  for (let t = 0; t < z.length; t++) if (Math.abs(z[t] - 0.7) > 0.03) assert.equal(x.facce[t], z[t] < 0.7 ? 1 : 0, `triangolo a quota ${z[t]}`)
  assert.ok(x.solco && x.solco[1] > 0.3 && !x.daGuardare, JSON.stringify(x.solco))
})

test('senza solco il taglio si fa lo stesso ma si segna «da guardare»', () => {
  const { s, z } = tubo(null), tutti = z.map((_, t) => t)
  const x = tagliaNelSolco(s, tutti, Uint8Array.from(z.map((q) => (q < 0.1 ? 1 : 0))), Uint8Array.from(z.map((q) => (q > 0.9 ? 1 : 0))))
  assert.ok(x.n > 0 && x.daGuardare, JSON.stringify(x.solco))
})

test('semi vuoti o sovrapposti si fermano col loro motivo', () => {
  const { s, z } = tubo(0.5), tutti = z.map((_, t) => t), vuoto = new Uint8Array(z.length), pieno = new Uint8Array(z.length).fill(1)
  assert.throws(() => tagliaNelSolco(s, tutti, vuoto, pieno), /semi vuoti/)
  assert.throws(() => tagliaNelSolco(s, tutti, pieno, pieno), /sovrappongono/)
})

test('la catena porta il pezzo fino al solco e i triangoli tolti non tornano al pezzo', () => {
  // la scansione ha visto lo «stivale» fino a quota 0,5 ma il solco è a 0,38: la catena lo riporta al solco
  const { s, z } = tubo(0.38), n = z.length
  const lab = Uint8Array.from(z.map((q) => (q < 0.5 ? 0 : 1))), sic = Uint8Array.from(z.map((q) => (q < 0.36 || q > 0.6 ? 90 : 40)))
  const p = propostaValida({ formato: 'pezzi-proposta/1', tipi: ['stivale', 'schiniere', 'da_classificare'], zone: ['gambe'], facce: n, lab: byteInTesto(lab), sicurezza: byteInTesto(sic), zona: byteInTesto(new Uint8Array(n)) })
  const c = catenaNelSolco(s, p), nuovo = testoInByte(c.proposta.lab, n)
  for (let t = 0; t < n; t++) {
    if (z[t] < 0.35) assert.equal(nuovo[t], 0, `quota ${z[t]}`)
    if (z[t] > 0.39 && z[t] < 0.4) assert.notEqual(nuovo[t], 0, `quota ${z[t]}`)
  }
  const e = c.esiti.find((x) => x.tipo === 'stivale')
  assert.ok(e && !e.daGuardare, JSON.stringify(c.esiti))
  const pz = pezziDaProposta(c.proposta, 60, c.dubbi)
  assert.ok(pz.some((q) => q.nome === 'stivale · gambe' && q.passi.some((x) => x.azione === 'taglio_solco' && x.da_guardare === false)))
})

test('un pezzo tagliato fuori da un solco ha «da guardare» nel nome', () => {
  const { s, z } = tubo(null), n = z.length
  const lab = Uint8Array.from(z.map((q) => (q < 0.5 ? 0 : 1))), sic = new Uint8Array(n).fill(90)
  const p = propostaValida({ formato: 'pezzi-proposta/1', tipi: ['stivale', 'schiniere'], zone: ['gambe'], facce: n, lab: byteInTesto(lab), sicurezza: byteInTesto(sic), zona: byteInTesto(new Uint8Array(n)) })
  const c = catenaNelSolco(s, p)
  assert.ok(pezziDaProposta(c.proposta, 60, c.dubbi).some((q) => q.nome.endsWith('· da guardare')))
})

test('la correzione a due pennellate taglia nel solco fra il pezzo e il vicino', () => {
  const { s, z } = tubo(0.55)
  const dentro = Uint8Array.from(z.map((q) => (q > 0.45 && q < 0.5 ? 1 : 0))), fuori = Uint8Array.from(z.map((q) => (q > 0.6 && q < 0.62 ? 1 : 0)))
  const x = tagliaInScatola(s, dentro, fuori)
  assert.ok(x && !x.daGuardare)
  for (let t = 0; t < z.length; t++) if (z[t] > 0.45 && Math.abs(z[t] - 0.55) > 0.03 && z[t] < 0.62) assert.equal(x.facce[t], z[t] < 0.55 ? 1 : 0, `quota ${z[t]}`)
  assert.equal(tagliaInScatola(s, dentro, new Uint8Array(z.length)), null)
})

test('il taglio nel solco all\'apertura è spento di base: si accende solo con «si» (Nico 22/12)', () => {
  assert.equal(taglioAutomaticoAcceso(null), false)
  assert.equal(taglioAutomaticoAcceso(undefined), false)
  assert.equal(taglioAutomaticoAcceso('no'), false)
  assert.equal(taglioAutomaticoAcceso('si'), true)
})
