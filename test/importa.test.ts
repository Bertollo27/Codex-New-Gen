// IMPORTA ASSET (specs/009): la filiera su una scheda di variante, in ordine, fino al censimento.

import { test } from 'node:test'
import assert from 'node:assert/strict'
import { bancoInMemoria, eseguiSimulata } from '../client/src/simulazioni/catalogo.ts'
import '../client/src/simulazioni/indice.ts'
import type { Importo } from '../condiviso/tipi.ts'

const lib = { libreria: 'superfici' }

test('una scheda alla volta, passi in ordine, nomi e codici fissi, censimento', async () => {
  const b = bancoInMemoria()
  const fai = (nome: string, d: object = {}) => eseguiSimulata(b, nome, { ...lib, ...d }) as Promise<Importo>
  let im = await fai('importa.leggi')
  assert.equal(im.scheda, null)
  assert.ok(im.schede.some((s) => s.nome === 'Assi di legno' && s.candidati === 22))
  await assert.rejects(fai('importa.apri', { nome: 'Pietra' }), /banco di prova/)
  im = await fai('importa.apri', { nome: 'Assi di legno' })
  assert.equal(im.scheda!.candidati.length, 22)
  await assert.rejects(fai('importa.apri', { nome: 'Assi di legno' }), /una scheda alla volta/)
  await assert.rejects(fai('importa.passo', { passo: 'analisi' }), /Prima il passo «Fonte»/)
  for (const passo of ['fonte', 'analisi', 'tag', 'nome']) im = await fai('importa.passo', { passo })
  const sc = im.scheda!
  const miele = sc.candidati.find((c) => c.nomeVecchio === 'assi comuni miele A')!
  assert.deepEqual([miele.valori.tinta, miele.valori.stato, miele.valori.lusso], ['miele', 'pulite', 'comune'])
  assert.equal(miele.nome, 'miele-pulite-comune-a')
  assert.match(miele.codice!, /^su-[0-9A-Z]{4}$/)
  assert.ok(miele.tag.some((t) => t.tag === 'interno'))
  assert.equal(new Set(sc.candidati.map((c) => c.nome)).size, 22, 'nomi tutti diversi')
  const bruciata = sc.candidati.find((c) => c.nomeVecchio === 'assi bruciate A')!
  assert.equal(bruciata.passi.find((p) => p.passo === 'analisi')!.esito, 'dubbio', 'troppo scura')
  // una correzione rinomina ma non cambia il codice
  im = await fai('importa.modifica', { id: miele.id, valori: { tinta: 'chiara' } })
  const dopo = im.scheda!.candidati.find((c) => c.id === miele.id)!
  assert.equal(dopo.codice, miele.codice); assert.match(dopo.nome, /^chiara-pulite-comune-/)
  await assert.rejects(fai('importa.decidi', { id: miele.id, decisione: 'fuori' }), /motivo/)
  await assert.rejects(fai('importa.chiudi'), /Mancano 22/)
  for (const c of im.scheda!.candidati) im = await fai('importa.decidi', c.id === bruciata.id ? { id: c.id, decisione: 'fuori', motivo: 'qualità bassa' } : { id: c.id, decisione: 'entra' })
  assert.ok(im.scheda!.passiFatti.includes('revisione'))
  im = await fai('importa.chiudi')
  assert.deepEqual(im.censimento.map((v) => [v.nome, v.motivo]), [['assi bruciate A', 'qualità bassa']])
  assert.equal(im.schede.find((s) => s.nome === 'Assi di legno')!.stato, 'chiusa')
  assert.equal(im.scheda!.chiusa, true)
})

test('gli assi della scheda si cambiano e i valori tolti spariscono dagli asset', async () => {
  const b = bancoInMemoria()
  const fai = (nome: string, d: object = {}) => eseguiSimulata(b, nome, { ...lib, ...d }) as Promise<Importo>
  await fai('importa.apri', { nome: 'Assi di legno' })
  await fai('importa.passo', { passo: 'fonte' })
  let im = await fai('importa.asse', { nome: 'cultura', valori: ['umana', 'nanica'] })
  assert.deepEqual(im.scheda!.assi.at(-1), { nome: 'cultura', valori: ['umana', 'nanica'] })
  im = await fai('importa.asse', { nome: 'tinta', valori: ['miele'] })
  assert.ok(im.scheda!.candidati.every((c) => !c.valori.tinta || c.valori.tinta === 'miele'))
  im = await fai('importa.asse', { nome: 'cultura', valori: [] })
  assert.ok(!im.scheda!.assi.some((a) => a.nome === 'cultura'))
})
