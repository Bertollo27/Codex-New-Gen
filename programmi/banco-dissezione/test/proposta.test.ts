// Prove della scansione a pezzi (specifica 020): la proposta si controlla, diventa pezzi per zona del corpo ancora da
// classificare, entra nel fascicolo accanto al modello o con «Importa analisi»; le zone salvano corpo, gruppo e tag.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { mkdtempSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { catena, leggiVoce } from '../../comune/src/fascicolo.ts'
import { contesto } from '../src/archivio/archivio.ts'
import { ErroreComune } from '../src/archivio/errori.ts'
import { accantoDi, incamera } from '../src/archivio/libreria.ts'
import { importa } from '../src/archivio/ponte.ts'
import { byteInTesto, impacchetta } from '../src/colore/bitset.ts'
import { NON_VISTO, pezziDaProposta, propostaValida } from '../src/colore/proposta.ts'
import { zoneValide } from '../src/colore/zone.ts'

const cartella = (p: string) => mkdtempSync(join(tmpdir(), p))
// 8 triangoli: due stivali nelle gambe (uno incerto), pelle e guanto nella mano sx, uno mai visto
const proposta = () => ({
  formato: 'pezzi-proposta/1', tipi: ['stivale', 'guanto', 'pelle', 'da_classificare'], zone: ['testa', 'busto', 'braccio_sx', 'braccio_dx', 'mano_sx', 'mano_dx', 'gambe'], facce: 8,
  lab: byteInTesto(Uint8Array.from([0, 0, 2, 1, 1, NON_VISTO, 3, 2])), sicurezza: byteInTesto(Uint8Array.from([90, 30, 80, 70, 70, 0, 10, 99])),
  zona: byteInTesto(Uint8Array.from([6, 6, 4, 4, 4, 1, 1, 0])), firma: { programma: 'studio-pezzi zone 0.1', facce: 8 },
})

test('la proposta diventa pezzi per zona del corpo, da classificare (la pelle no), senza i triangoli mai visti', () => {
  const pz = pezziDaProposta(propostaValida(proposta()))
  assert.deepEqual(pz.map((p) => [p.nome, p.corpo, p.materiale, [...p.facce].join(''), p.incerti]), [
    ['pelle · testa', 'testa', 'pelle', '00000001', 0],
    ['da classificare · busto', 'busto', 'da taggare', '00000010', 1],
    ['guanto · mano sx', 'mano_sx', 'da taggare', '00011000', 0],
    ['pelle · mano sx', 'mano_sx', 'pelle', '00100000', 0],
    ['stivale · gambe', 'gambe', 'da taggare', '11000000', 1],
  ])
})

test('una proposta sbagliata si ferma col suo motivo', () => {
  const no = (x: unknown) => { try { propostaValida(x) } catch (e) { assert.ok(e instanceof ErroreComune); return e.message } assert.fail('accettata') }
  assert.match(no({ ...proposta(), formato: 'altro' }), /formato/)
  assert.match(no({ ...proposta(), lab: byteInTesto(new Uint8Array(7)) }), /un byte per triangolo/)
  assert.match(no({ ...proposta(), zona: byteInTesto(Uint8Array.from([9, 0, 0, 0, 0, 0, 0, 0])) }), /fuori scala/)
  assert.match(no({ ...proposta(), tipi: ['Stivale!'] }), /tipi/)
})

test('la scansione accanto al modello entra con lui; con «Importa analisi» la stessa non si importa due volte', () => {
  const ctx = contesto(cartella('banco-dati-')), dir = cartella('origine-'), f = join(dir, 'VULKAROS.glb')
  writeFileSync(f, 'vulkaros'); writeFileSync(join(dir, 'vulkaros.pezzi_proposta.json'), JSON.stringify(proposta()))
  const r = incamera(ctx, f)
  assert.deepEqual(r.importate, ['pezzi_proposta'])
  assert.equal(catena(ctx, r.fascicolo.codice).find((s) => s.voce === 'pezzi_proposta')?.stato, 'fatto')
  assert.equal((leggiVoce(ctx, { codice: r.fascicolo.codice, voce: 'pezzi_proposta' }).dati as { facce: number }).facce, 8)
  assert.deepEqual(importa(ctx, { codice: r.fascicolo.codice, json: proposta() }), { importate: [], saltate: ['pezzi_proposta'] })
})

test('le zone del colore tengono zona del corpo, gruppo, tag, zone confermate e zone in più; rifiutano i valori sbagliati', () => {
  const facce = impacchetta(Uint8Array.from([1, 1, 0, 0])), base = { formato: 'zone-colore/1', triangoli: 4, confermate: ['gambe', 'gambe'], corpi_extra: ['mantello'] }
  const z = zoneValide({ ...base, zone: [{ id: 'z-1', nome: 'stivale · gambe', materiale: 'cuoio', nascosta: false, spenta: false, passi: [], facce, corpo: 'gambe', gruppo: 'Vestito', tag: ['cuoio ', 'cuoio', 'simmetrico'] }] })
  assert.deepEqual([z.zone[0].corpo, z.zone[0].gruppo, z.zone[0].tag, z.confermate, z.corpi_extra], ['gambe', 'Vestito', ['cuoio', 'simmetrico'], ['gambe'], ['mantello']])
  assert.throws(() => zoneValide({ ...base, zone: [{ id: 'z-1', nome: 'x', materiale: 'cuoio', passi: [], facce, gruppo: 'Mobili' }] }), /gruppo sconosciuto/)
  assert.throws(() => zoneValide({ ...base, confermate: ['Gambe!'], zone: [] }), /confermate/)
})

test('i gruppi composti tengono i loro pezzi; pezzi sconosciuti o in due gruppi si fermano', () => {
  const f1 = impacchetta(Uint8Array.from([1, 0, 0, 0])), f2 = impacchetta(Uint8Array.from([0, 1, 0, 0])), f3 = impacchetta(Uint8Array.from([0, 0, 1, 0]))
  const zone = [['z-1', f1], ['z-2', f2], ['z-3', f3]].map(([id, facce]) => ({ id, nome: id, materiale: 'cuoio', passi: [], facce }))
  const base = { formato: 'zone-colore/1', triangoli: 4, zone }
  const z = zoneValide({ ...base, insiemi: [{ id: 'g-1', nome: ' stivale sx ', pezzi: ['z-1', 'z-2'] }] })
  assert.deepEqual(z.insiemi, [{ id: 'g-1', nome: 'stivale sx', pezzi: ['z-1', 'z-2'] }])
  assert.equal(zoneValide(base).insiemi, undefined)
  assert.throws(() => zoneValide({ ...base, insiemi: [{ id: 'g-1', nome: 'a', pezzi: ['z-9'] }] }), /pezzo sconosciuto/)
  assert.throws(() => zoneValide({ ...base, insiemi: [{ id: 'g-1', nome: 'a', pezzi: ['z-1'] }, { id: 'g-2', nome: 'b', pezzi: ['z-1'] }] }), /altro gruppo/)
  assert.throws(() => zoneValide({ ...base, insiemi: [{ id: 'g-1', nome: '', pezzi: ['z-1'] }] }), /serve un nome/)
})

test('la scansione col nome del file accanto al modello entra anche lei; lo stesso nome non si prende due volte', () => {
  const ctx = contesto(cartella('banco-dati-')), dir = cartella('origine-'), f = join(dir, 'BRYVORA — The Iron Bulwark.glb')
  writeFileSync(f, 'bryvora'); writeFileSync(join(dir, 'BRYVORA — The Iron Bulwark.pezzi_proposta.json'), JSON.stringify(proposta()))
  assert.deepEqual(incamera(ctx, f).importate, ['pezzi_proposta'])
  assert.equal(accantoDi(join(dir, 'vulkaros.glb')).length, 2)
})
