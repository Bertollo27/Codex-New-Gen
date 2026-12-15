// La LIBRERIA DEI MATERIALI (specs/012-libreria-materiali): codici fissi, combinazioni col campo d'uso, prova,
// copertura, scelta, revisione e campioni, nel file comune delle librerie.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { mkdtempSync } from 'node:fs'
import { join } from 'node:path'
import { tmpdir } from 'node:os'
import { chiudiLibrerie, librerie } from '../server/librerie/anagrafe.ts'
import * as m from '../server/librerie/materiali.ts'
import { esegui } from '../server/azioni/catalogo.ts'
import '../server/azioni/indice.ts'

const nuova = () => { const dati = mkdtempSync(join(tmpdir(), 'mat-')); return { dati, l: librerie(dati) } }
const assi = () => ({
  nome: 'Assi', ricetta: 'assi', origine: 'nostro', stile: { mondo: ['medievale'], resa: ['disegno'] },
  misura: { verso: 'orizzontale', venatura: 'lungo x', ripetibile: true, note: '' },
  dove: { tipo: ['pavimento', 'muro'], materiale: ['legno chiaro'] },
  assi: [
    { nome: 'rilievo', valori: [
      { nome: 'integro', base: true, cambia: [], dove: { condizione: ['integro'] } },
      { nome: 'rotto', cambia: ['rilievo suo'], dove: { condizione: ['in rovina'] } },
      { nome: 'consumato', cambia: ['rilievo leggero'], dove: {} },
    ] },
    { nome: 'lusso', valori: [
      { nome: 'comune', base: true, cambia: ['ruvidezza'], dove: { ceto: ['povero', 'comune'] } },
      { nome: 'lussuoso', cambia: ['lucido'], dove: { ceto: ['ricco'], ambiente: ['interno'] } },
    ] },
  ],
  esclusioni: [{ se: { lusso: ['lussuoso'] }, con: { rilievo: ['rotto'] }, perche: 'la cera non sopravvive ai crolli' }],
  sa_fare: { rilievo: ['rotto'] },
})

test('una scheda nuova prende i codici ms- e mv-, e le combinazioni si calcolano col loro campo d\'uso', () => {
  const { l } = nuova()
  const r = m.salva(l, assi())
  assert.equal(r.scheda.codice, 'ms-0001')
  assert.deepEqual(r.scheda.assi.flatMap((a) => a.valori.map((v) => v.codice)), ['mv-0001', 'mv-0002', 'mv-0003', 'mv-0004', 'mv-0005'])
  assert.deepEqual(r.combinazioni, { tutte: 6, escluse: [{ nome: 'assi · rotto · lussuoso', perche: 'la cera non sopravvive ai crolli' }], senza_uso: 0, valide: 5 })
  assert.deepEqual(r.prova, { errori: [], dafare: [], avvisi: [] })
  const c = m.elencoCombinazioni(l, { materiale: 'ms-0001' })
  assert.equal(c[0].codice, 'ms-0001:mv-0001.mv-0004')
  assert.deepEqual(c[0].campo.ceto, ['povero', 'comune'])
  assert.deepEqual(c[0].campo.condizione, ['integro'])
  assert.deepEqual(c.find((x) => x.valori.lusso === 'lussuoso')!.campo.ambiente, ['interno'])
  // un secondo materiale continua la numerazione: i codici mv- sono unici in tutta la libreria
  const s2 = m.salva(l, { ...assi(), nome: 'Assi scure' })
  assert.equal(s2.scheda.codice, 'ms-0002')
  assert.equal(s2.scheda.assi[0].valori[0].codice, 'mv-0006')
  assert.throws(() => m.salva(l, { ...assi(), nome: 'Terza', assi: [{ nome: 'x', valori: [{ codice: 'mv-0001', nome: 'a', base: true, cambia: [], dove: {} }] }] }), /già di un valore di ms-0001/)
  assert.throws(() => m.salva(l, { ...assi(), codice: undefined }), /già un materiale «Assi»/)
  assert.deepEqual(m.elenco(l).map((x) => x.codice), ['ms-0001', 'ms-0002'])
})

test('la prova trova gli errori di catalogazione e i rilievi che la ricetta non sa fare', () => {
  const { l } = nuova()
  const s = assi()
  s.assi[0].valori[2] = { nome: 'consumato', cambia: [], dove: { condizione: ['sfasciato'] } }
  s.assi[1].valori[1].base = true
  s.sa_fare = { rilievo: [] }
  s.esclusioni.push({ se: { colore: ['blu'] }, con: { lusso: ['dorato'] }, perche: 'prova' } as never)
  const p = m.salva(l, s).prova
  assert.ok(p.errori.includes('rilievo «consumato»: non dice cosa cambia rispetto alla base'))
  assert.ok(p.errori.includes('rilievo «consumato»: «sfasciato» non è una parola di condizione'))
  assert.ok(p.errori.includes('Asse lusso: serve un solo valore di base'))
  assert.ok(p.errori.includes('Esclusione «prova»: l\'asse colore non esiste'))
  assert.ok(p.errori.includes('Esclusione «prova»: lusso «dorato» non esiste'))
  assert.deepEqual(p.dafare, ['rilievo «rotto»: vuole un rilievo suo e la ricetta non lo sa ancora fare'])
  // una parola nuova nel vocabolario del dove toglie l'errore
  m.aggiungiParola(l, { campo: 'condizione', parola: 'Sfasciato' })
  assert.ok(m.parole(l).condizione.includes('sfasciato'))
  assert.ok(!m.libreria(l, { materiale: 'ms-0001' }).prova.errori.some((e) => e.includes('sfasciato')))
  assert.throws(() => m.aggiungiParola(l, { campo: 'colore', parola: 'blu' }), /Campo del dove/)
  assert.throws(() => m.salva(l, { ...assi(), assi: [] }), /almeno un asse/)
  assert.throws(() => m.salva(l, { ...assi(), misura: { verso: 'x' } }), /La misura vuole/)
})

test('copertura e scelta: i buchi per uso, la stessa combinazione per il gruppo e A/B/C per forma', () => {
  const { l } = nuova()
  m.salva(l, assi())
  const c = m.copertura(l, { materiale: 'ms-0001' })
  assert.deepEqual(c.valori_righe, ['povero', 'comune', 'ricco'])
  assert.equal(c.conta[0][c.valori_colonne.indexOf('integro')], 2)   // integro e consumato
  assert.equal(c.conta[2][c.valori_colonne.indexOf('in rovina')], 1)  // solo consumato: rotto e lussuoso si escludono
  assert.equal(c.buchi, 0)
  assert.throws(() => m.copertura(l, { materiale: 'ms-0001', righe: 'ceto', colonne: 'ceto' }), /due campi diversi/)
  const una = m.scegli(l, { materiale: 'ms-0001', luogo: { ceto: 'ricco' }, gruppo: 'stanza 1', forma: 'f1' })!
  assert.equal(una.combinazione.valori.lusso, 'lussuoso')
  assert.deepEqual(m.scegli(l, { materiale: 'ms-0001', luogo: { ceto: 'ricco' }, gruppo: 'stanza 1', forma: 'f1' }), una)
  assert.equal(m.scegli(l, { materiale: 'ms-0001', luogo: { ceto: 'ricco', condizione: 'in rovina' } })!.combinazione.valori.rilievo, 'consumato')
  assert.equal(m.scegli(l, { materiale: 'ms-0001', luogo: { ceto: 'ricco', ambiente: 'esterno' } }), null)
  assert.equal(m.scegli(l, { materiale: 'ms-0001', luogo: { ambiente: 'esterno' } })!.combinazione.valori.lusso, 'comune')
  assert.equal(m.schedaPer(l, { tipo: 'muro', materiale: 'legno chiaro' })!.codice, 'ms-0001')
  assert.equal(m.schedaPer(l, { tipo: 'muro', materiale: 'pietra' }), null)
})

test('la revisione cambia per sempre la regola del valore e resta se la scheda si risalva', () => {
  const { dati, l } = nuova()
  m.salva(l, assi())
  let r = m.decidi(l, { materiale: 'ms-0001', valore: 'mv-0003', esito: 'rilievo suo', nota: 'si vede bene' })
  assert.deepEqual(r.scheda.assi[0].valori[2].cambia, ['rilievo suo'])
  assert.ok(r.prova.dafare.includes('rilievo «consumato»: vuole un rilievo suo e la ricetta non lo sa ancora fare'))
  r = m.decidi(l, { materiale: 'ms-0001', valore: 'mv-0002', esito: 'fuori' })
  assert.deepEqual(r.scheda.assi[0].valori.map((v) => v.nome), ['integro', 'consumato'])
  assert.equal(r.combinazioni.tutte, 4)
  // si scambiano due nomi e si toglie lussuoso: le decisioni dei valori rimasti restano
  const s = { ...assi(), codice: 'ms-0001', esclusioni: [] }
  s.assi[0].valori = [{ codice: 'mv-0001', nome: 'integro', base: true, cambia: [], dove: {} }, { codice: 'mv-0002', nome: 'consumato', cambia: ['colore'], dove: {} }, { codice: 'mv-0003', nome: 'rotto', cambia: ['rilievo leggero'], dove: {} }] as never
  s.assi[1].valori = [{ ...s.assi[1].valori[0], codice: 'mv-0004' }] as never
  r = m.salva(l, s)
  assert.deepEqual(Object.keys(r.decisioni).sort(), ['mv-0002', 'mv-0003'])
  chiudiLibrerie()
  r = m.libreria(librerie(dati), { materiale: 'ms-0001' })
  assert.equal(r.decisioni['mv-0003'].nota, 'si vede bene')
  assert.deepEqual(r.scheda.assi[1].valori.map((v) => v.codice), ['mv-0004'])
  r = m.decidi(librerie(dati), { materiale: 'ms-0001', valore: 'mv-0002', esito: 'da rivedere' })
  assert.deepEqual(Object.keys(r.decisioni), ['mv-0003'])
  assert.throws(() => m.decidi(librerie(dati), { materiale: 'ms-0001', valore: 'mv-0099', esito: 'fuori' }), /Valore sconosciuto/)
  assert.throws(() => m.decidi(librerie(dati), { materiale: 'ms-0001', valore: 'mv-0001', esito: 'forse' }), /Esito/)
})

test('i campioni: il lavoro da cuocere e gli avvisi quando la misura non torna con la scheda', () => {
  const { l } = nuova()
  m.salva(l, assi())
  const w = m.lavoroCampioni(l, { materiale: 'ms-0001' })
  assert.deepEqual(w.campioni.map((c) => `${c.asse}:${c.valore}:${c.combinazione}`), [':base:ms-0001:mv-0001.mv-0004', 'rilievo:rotto:ms-0001:mv-0002.mv-0004', 'rilievo:consumato:ms-0001:mv-0003.mv-0004', 'lusso:lussuoso:ms-0001:mv-0001.mv-0005'])
  const r = m.registraCampioni(l, { materiale: 'ms-0001', elenco: [
    { asse: 'rilievo', valore: 'consumato', combinazione: 'x', file: 'consumato.png', rilievo: 0.01, colore: 0.2 },
    { asse: 'lusso', valore: 'lussuoso', combinazione: 'y', file: 'lussuoso.png', rilievo: 0.5, colore: 0.01 },
  ] })
  assert.equal(r.campioni.elenco.length, 2)
  assert.deepEqual(r.prova.avvisi, [
    'lusso «lussuoso»: il campione cambia il rilievo (0.50) ma la scheda non lo dice',
    'rilievo «consumato»: la scheda dice che cambia il rilievo ma il campione ha il rilievo della base',
    'rilievo «consumato»: il campione cambia il colore (0.20) ma la scheda non lo dice',
  ])
  assert.equal(m.registraCampioni(l, { materiale: 'ms-0001', elenco: [] }).campioni.cotti, null)
  assert.throws(() => m.registraCampioni(l, { materiale: 'ms-0001', elenco: [{ valore: 'x' }] }), /Ogni campione/)
})

test('le azioni del catalogo arrivano alla libreria comune', () => {
  const { dati } = nuova()
  const b = (nome: string, x: unknown) => esegui({ dati } as never, nome, x)
  const r = b('materiale.salva', assi()) as { scheda: { codice: string } }
  assert.equal(r.scheda.codice, 'ms-0001')
  assert.equal((b('materiale.combinazioni', { materiale: 'ms-0001' }) as unknown[]).length, 5)
  assert.ok((b('materiale.parole', {}) as Record<string, string[]>).ambiente.includes('esterno'))
})
