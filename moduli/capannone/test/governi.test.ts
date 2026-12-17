// LE PROVE DEI GOVERNI (capannone, motore politico, tappa 2): forma fissa da lore/campagna/libera, cambio solo con nodo
// o master, governante che cambia, cariche e successioni per forma, card solo per il reggente fuori dalla storia, PNG
// legati alla storia che scompaiono invece di morire e la segnalazione di chi «muore» spesso, Annulla a cascata.

import { test } from 'node:test'
import assert from 'node:assert/strict'
import { Giornale } from '../motori/giornale/giornale.ts'
import { Politica } from '../motori/politica/politica.ts'
import { Governi, formaDi } from '../motori/politica/governi.ts'
import type { Carica, Successione } from '../forme/governi.ts'

const GIORNO = 1440
const CARICHE: Carica[] = [{ id: 'sovrano', nome: 'Sovrano', reggente: true }, { id: 'cancelliere', nome: 'Cancelliere', nominataDa: 'sovrano' }, { id: 'capitano', nome: 'Capitano' }]
function mondo(successione: Successione = 'ereditaria', o: ConstructorParameters<typeof Governi>[1] = {}) {
  const g = new Giornale(':memory:')
  const p = new Politica(g)
  p.fonda({ codice: 'FZ-1', nome: 'Casa Reale', tipo: 'casata' }, 0)
  p.entra('P-re', 'FZ-1', 'capo', 0)
  p.entra('P-a', 'FZ-1', 'dignitario', 0)
  p.entra('P-b', 'FZ-1', 'dignitario', 0)
  p.entra('P-c', 'FZ-1', 'membro', 0)
  const gv = new Governi(p, o)
  gv.istituisci({ area: 'A-1', ...formaDi({ campagna: 'monarchia', libera: 'consiglio' }), successione, fazione: 'FZ-1', cariche: CARICHE }, 0)
  gv.nomina('A-1', 'sovrano', 'P-re', 0)
  gv.nomina('A-1', 'cancelliere', 'P-a', 0)
  gv.nomina('A-1', 'capitano', 'P-b', 0)
  return { g, p, gv }
}
const muori = (g: Giornale, persona: string, quando = 10, storia = false) => g.scrivi({ genere: 'morte', chi: [persona], quando, origine: 'banco', da: 'prova', dati: storia ? { storia: true } : {} })

test('forma: dalla lore se impostata, poi dalla campagna, altrimenti libera', () => {
  assert.deepEqual(formaDi({ lore: 'teocrazia', campagna: 'monarchia', libera: 'x' }), { forma: 'teocrazia', origineForma: 'lore' })
  assert.deepEqual(formaDi({ lore: ' ', campagna: 'monarchia', libera: 'x' }), { forma: 'monarchia', origineForma: 'campagna' })
  assert.deepEqual(formaDi({ libera: 'consiglio' }), { forma: 'consiglio', origineForma: 'libera' })
})

test('forma fissa: cambia solo con un nodo o la mano del master; chi governa invece può cambiare', () => {
  const { p, gv } = mondo()
  p.fonda({ codice: 'FZ-2', nome: 'Usurpatori', tipo: 'casata' }, 0)
  assert.equal(gv.cambiaGovernante('A-1', 'FZ-2', 5).fazione, 'FZ-2')
  assert.equal(gv.governo('A-1')!.forma, 'monarchia')
  assert.throws(() => gv.istituisci({ ...gv.governo('A-1')!, forma: 'repubblica' }, 6), /fissa/)
  assert.throws(() => gv.cambiaForma('A-1', 'repubblica', 'elettiva', 6), /nodo di quest/)
  const r = gv.cambiaForma('A-1', 'repubblica', 'elettiva', 7, { nodo: 'N-12' })
  assert.deepEqual([r.forma, r.successione, r.fazione], ['repubblica', 'elettiva', 'FZ-2'])
  assert.equal(gv.cambiaForma('A-1', 'monarchia', 'ereditaria', 8, { origine: 'master' }).forma, 'monarchia')
  assert.throws(() => gv.istituisci({ area: 'A-2', forma: 'x', origineForma: 'libera', successione: 'elettiva', fazione: 'FZ-1', cariche: [{ id: 'a', nome: 'A' }] }, 0), /reggente/)
})

test('morte di una carica minore: il successore parte da solo, e la persona esce dalle fazioni', () => {
  const { g, p, gv } = mondo('nomina', { stima: (da, verso) => (da === 'P-re' && verso === 'P-c' ? 50 : 0) })
  muori(g, 'P-a')
  assert.equal(gv.titolare('A-1', 'cancelliere').persona, 'P-c', 'il sovrano nomina chi stima di più')
  assert.equal(p.rango('P-a', 'FZ-1'), null)
  assert.equal(gv.vivo('P-a'), false)
  assert.deepEqual(gv.proposte(), [])
  assert.throws(() => gv.nomina('A-1', 'capitano', 'P-a', 20), /morto/)
})

test('morte del reggente fuori dalla storia: proposta per la card con successore e trama; il master conferma o sceglie', () => {
  const { g, p, gv } = mondo('ereditaria', { trama: (x) => (x === 'P-re' ? ['N-3 «Il re chiede aiuto»'] : []) })
  muori(g, 'P-re')
  const [pr] = gv.proposte()
  assert.deepEqual([pr.carica, pr.defunto, pr.successore, pr.trama], ['sovrano', 'P-re', 'P-a', ['N-3 «Il re chiede aiuto»']])
  assert.equal(gv.titolare('A-1', 'sovrano').persona, 'P-re', 'finché il master non conferma la carica resta com\'era')
  assert.equal(p.capo('FZ-1')?.persona, 'P-a', 'dentro la fazione sale da solo il più alto in rango')
  assert.equal(gv.conferma(pr.codice, 20, 'P-b').persona, 'P-b', 'il master può scegliere un altro')
  assert.deepEqual(gv.proposte(), [])
})

test('il successore proposto muore prima della conferma: la card e la conferma passano al successivo vivo', () => {
  const { g, gv } = mondo('ereditaria')
  muori(g, 'P-re')
  assert.equal(gv.proposte()[0].successore, 'P-a')
  muori(g, 'P-a', 15, true)
  const [pr] = gv.proposte()
  assert.notEqual(pr.successore, 'P-a')
  assert.match(pr.perche, /è morto/)
  assert.throws(() => gv.conferma(pr.codice, 20, 'P-a'), /morto/)
  const t = gv.conferma(pr.codice, 20)
  assert.equal(t.persona, pr.successore)
  assert.equal(gv.vivo(t.persona!), true)
})

test('morte del reggente dalla storia: la successione parte da sola', () => {
  const { g, p, gv } = mondo('elettiva', { stima: (_da, verso) => (verso === 'P-b' ? 30 : 0) })
  p.entra('P-d', 'FZ-1', 'dignitario', 0)
  muori(g, 'P-re', 10, true)
  assert.equal(gv.titolare('A-1', 'sovrano').persona, 'P-b', 'il collegio elegge chi stima di più')
  assert.deepEqual(gv.proposte(), [])
})

test('scartata la proposta la carica resta vacante; annullata la morte torna tutto com\'era', () => {
  const { g, p, gv } = mondo()
  const m = muori(g, 'P-re')
  gv.scarta(gv.proposte()[0].codice, 20)
  assert.equal(gv.titolare('A-1', 'sovrano').persona, null)
  g.annulla(m.codice, 'prova')
  assert.equal(gv.titolare('A-1', 'sovrano').persona, 'P-re')
  assert.equal(gv.vivo('P-re'), true)
  assert.equal(p.capo('FZ-1')?.persona, 'P-re')
  assert.equal(p.rango('P-a', 'FZ-1'), 'dignitario')
  assert.deepEqual(gv.proposte(), [])
})

test('PNG legati alla storia: scompaiono un mese invece di morire, chi «muore» spesso si segnala', () => {
  const { g, p, gv } = mondo('ereditaria', { legatoAStoria: (x) => x === 'P-b' })
  for (const giorno of [1, 40, 80]) muori(g, 'P-b', giorno * GIORNO)
  assert.equal(gv.vivo('P-b'), true)
  assert.equal(gv.presente('P-b', 81 * GIORNO), false, 'scomparso per un mese')
  assert.equal(gv.presente('P-b', 111 * GIORNO), true, 'torna dopo un mese')
  assert.equal(p.rango('P-b', 'FZ-1'), 'dignitario')
  assert.equal(gv.titolare('A-1', 'capitano').persona, 'P-b')
  assert.deepEqual(gv.segnalazioni(81 * GIORNO).map((s) => `${s.persona}:${s.volte}`), ['P-b:3'])
  // la storia invece lo uccide davvero
  muori(g, 'P-b', 120 * GIORNO, true)
  assert.equal(gv.vivo('P-b'), false)
})

test('riletto dal giornale: stessi governi, titolari, proposte e morti', () => {
  const { g, p, gv } = mondo()
  muori(g, 'P-a')
  muori(g, 'P-re', 20)
  const gv2 = new Governi(p)
  assert.deepEqual(gv2.cariche('A-1'), gv.cariche('A-1'))
  assert.deepEqual(gv2.proposte(), gv.proposte())
  assert.equal(gv2.vivo('P-a'), false)
})
