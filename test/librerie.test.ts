// L'ANAGRAFE COMUNE DEGLI ASSET (specs/010): codici fissi, cartelle dal nome dell'export, indice, revisione, crediti, censimento.
import { test, after } from 'node:test'
import assert from 'node:assert/strict'
import { mkdtempSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { esegui } from '../server/azioni/indice.ts'
import { chiudiLibrerie } from '../server/librerie/anagrafe.ts'
import type { Asset, RiepilogoCensimento, SchedaLibreria } from '../condiviso/tipi.ts'

const radice = mkdtempSync(join(tmpdir(), 'ng-librerie-'))
after(() => { chiudiLibrerie(); rmSync(radice, { recursive: true, force: true }) })
const fai = async <T>(nome: string, dati: Record<string, unknown> = {}) => await esegui({ dati: radice }, nome, dati) as T

test('scheda di variante, asset col codice fisso e cartella dal nome dell\'export', async () => {
  const sc = await fai<SchedaLibreria>('libreria.scheda.crea', { libreria: 'superfici', nome: 'Assi di legno', assi: [{ nome: 'tinta', valori: ['miele', 'scura'] }, { nome: 'stato', valori: ['pulite', 'rotte'] }] })
  assert.match(sc.codice, /^sv-[0-9A-Z]{4}$/); assert.equal(sc.cartella, 'superfici/assi-di-legno')
  await assert.rejects(fai('libreria.scheda.crea', { libreria: 'superfici', nome: 'assi di legno' }), /già la scheda/)
  const a = await fai<Asset>('asset.registra', { libreria: 'superfici', scheda: sc.codice, nome: 'Miele pulite A', estensione: 'webp', valori: { tinta: 'miele', stato: 'pulite' }, tag: ['Interno', 'taverna'], origine: 'vecchio', fonte: 'aa98a749' })
  assert.match(a.codice, /^su-[0-9A-Z]{4}$/)
  assert.deepEqual([a.cartella, a.nome, a.tag, a.revisione.stato], ['superfici/assi-di-legno', 'miele-pulite-a', ['interno', 'taverna'], 'in revisione'])
  await assert.rejects(fai('asset.registra', { libreria: 'superfici', scheda: sc.codice, nome: 'miele-pulite-a', estensione: 'webp' }), /C'è già/)
  await assert.rejects(fai('asset.registra', { libreria: 'superfici', scheda: sc.codice, nome: 'x', estensione: 'webp', valori: { tinta: 'blu' } }), /non è un valore/)
  await assert.rejects(fai('asset.registra', { libreria: 'superfici', nome: 'x', estensione: 'webp', origine: 'vecchio' }), /fonte/)
  // rinominare e spostare non cambia il codice; l'indice risponde dal percorso
  const b = await fai<Asset>('asset.cambia', { codice: a.codice, nome: 'superfici/legno/miele-chiara-a' })
  assert.deepEqual([b.codice, b.cartella, b.nome], [a.codice, 'superfici/legno', 'miele-chiara-a'])
  assert.equal((await fai<Asset>('asset.leggi', { percorso: 'superfici/legno/miele-chiara-a' })).codice, a.codice)
  await assert.rejects(fai('asset.leggi', { percorso: 'superfici/assi-di-legno/miele-pulite-a' }), /Nessun asset/)
  // togliere un valore dagli assi lo toglie dagli asset
  await fai('libreria.scheda.assi', { codice: sc.codice, assi: [{ nome: 'tinta', valori: ['scura'] }, { nome: 'stato', valori: ['pulite', 'rotte'] }] })
  assert.deepEqual((await fai<Asset>('asset.leggi', { codice: a.codice })).valori, { stato: 'pulite' })
  // riaprendo il file l'indice si riempie da capo con gli stessi dati
  chiudiLibrerie()
  assert.equal((await fai<Asset>('asset.leggi', { codice: a.codice })).nome, 'miele-chiara-a')
  assert.equal((await fai<SchedaLibreria[]>('libreria.schede', { libreria: 'superfici' })).length, 1)
})

test('revisione coi voti: dieci voti decidono, 5 a 5 è pareggio, il master decide sempre; bocciati fuori da elenco e crediti', async () => {
  const credito = { autore: 'Qualcuno', titolo: 'Planks', fonte: 'https://esempio/x', licenza: 'CC0', servizio: 'polyhaven', id: 'x' }
  await assert.rejects(fai('asset.registra', { libreria: 'superfici', nome: 'pietra/esterna', estensione: 'webp', origine: 'esterno', credito: { ...credito, licenza: 'CC BY-NC' } }), /Licenza non ammessa/)
  const p = await fai<Asset>('asset.registra', { libreria: 'superfici', nome: 'pietra/esterna', estensione: 'webp', origine: 'esterno', credito })
  for (let i = 0; i < 5; i++) await fai('asset.vota', { codice: p.codice, voto: 'si' })
  for (let i = 0; i < 4; i++) await fai('asset.vota', { codice: p.codice, voto: 'no', motivo: 'giunture visibili' })
  const pari = await fai<Asset>('asset.vota', { codice: p.codice, voto: 'no' })
  assert.equal(pari.revisione.stato, 'pareggio'); assert.equal(pari.revisione.motivi.length, 4)
  await assert.rejects(fai('asset.vota', { codice: p.codice, voto: 'si' }), /decide il master/)
  assert.equal((await fai<{ codice: string }[]>('asset.crediti', { libreria: 'superfici' })).length, 1)
  await fai('asset.decidi', { codice: p.codice, esito: 'bocciato' })
  assert.equal((await fai<unknown[]>('asset.crediti')).length, 0)
  assert.ok(!(await fai<Asset[]>('asset.elenco', { libreria: 'superfici' })).some((x) => x.codice === p.codice))
  assert.equal((await fai<Asset[]>('asset.elenco', { libreria: 'superfici', stato: 'bocciato' })).length, 1)
  const di = await fai<Asset>('asset.decidi', { codice: p.codice, esito: 'in revisione' })
  assert.deepEqual(di.revisione, { stato: 'in revisione', si: 0, no: 0, motivi: [] })
})

test('il censimento tiene ciò che resta fuori, una volta per fonte, con il riepilogo', async () => {
  await fai('asset.escludi', { libreria: 'superfici', fonte: '925eb749', nome: 'assi bruciate A', motivo: 'qualità bassa' })
  await fai('asset.escludi', { libreria: 'superfici', fonte: '78493c9e', nome: 'assi bruciate B', motivo: 'doppione' })
  await fai('asset.escludi', { libreria: 'superfici', fonte: '78493c9e', nome: 'assi bruciate B', motivo: 'qualità bassa' })
  await assert.rejects(fai('asset.escludi', { libreria: 'superfici', fonte: 'x', nome: 'y' }), /motivo/)
  const c = await fai<RiepilogoCensimento>('asset.censimento', { libreria: 'superfici' })
  assert.equal(c.voci.length, 2); assert.deepEqual(c.perMotivo, { 'qualità bassa': 2 }); assert.deepEqual(c.perScheda, { 'senza scheda': 2 })
  assert.equal(c.entrati, 1)
  await assert.rejects(fai('asset.elenco', { libreria: 'suoni' }), /Libreria sconosciuta/)
})
