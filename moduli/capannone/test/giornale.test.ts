// LE PROVE DEL GIORNALE DEI FATTI (capannone, passo 2): scrivere, sapere, cercare, ascoltare, annullare, e il giornale
// sul banco con le sonde verdi e lo stesso stato a parità di seme.

import { test, after } from 'node:test'
import assert from 'node:assert/strict'
import { existsSync, mkdtempSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { Giornale, MESE, fileDelGiornale } from '../motori/giornale/giornale.ts'
import { motoreGiornale } from '../banco/motori/giornale.ts'
import { SCALE } from '../banco/scenario.ts'
import { gira } from '../banco/giro.ts'
import type { FattoNuovo } from '../forme/fatti.ts'

const radice = mkdtempSync(join(tmpdir(), 'ng-giornale-'))
after(() => rmSync(radice, { recursive: true, force: true }))
const base = (x: Partial<FattoNuovo> = {}): FattoNuovo => ({ genere: 'offesa', chi: ['P-1'], a: ['P-2'], testimoni: ['P-3'], quando: 15, origine: 'banco', da: 'prova', ...x })

test('scrivere: codici in fila, chi lo sa e chi no, segreti', () => {
  const g = new Giornale(':memory:')
  const a = g.scrivi(base({ gravita: 'serio', dati: { parole: 3 } }))
  const b = g.scrivi(base({ genere: 'furto', segreto: true, quando: 30 }))
  assert.equal(a.codice, 'FT-1')
  assert.equal(b.codice, 'FT-2')
  assert.deepEqual(g.fatto('FT-1'), a)
  for (const p of ['P-1', 'P-2', 'P-3']) assert.ok(g.conosce(p, 'FT-1'), `${p} sa l'offesa`)
  assert.ok(g.conosce('P-1', 'FT-2') && g.conosce('P-3', 'FT-2'), 'chi ruba e chi vede sanno il furto')
  assert.equal(g.conosce('P-2', 'FT-2'), false, 'il derubato non sa chi è stato')
  assert.equal(g.conosce('P-9', 'FT-1'), false)
  assert.equal(g.impara('P-2', 'FT-2', 45, 'voci'), true)
  assert.equal(g.impara('P-2', 'FT-2', 50, 'voci'), false, 'lo sapeva già')
  assert.ok(g.conosce('P-2', 'FT-2'))
  assert.deepEqual(g.conti(), { fatti: 2, annullati: 0, conoscenze: 6 })
  g.chiudi()
})

test('scrivere: i dati sbagliati non entrano e non lasciano mezzi fatti', () => {
  const g = new Giornale(':memory:')
  assert.throws(() => g.scrivi(base({ genere: 'Offesa!' })), /Genere/)
  assert.throws(() => g.scrivi(base({ chi: [] })), /almeno chi/)
  assert.throws(() => g.scrivi(base({ quando: -1 })), /minuti/)
  assert.throws(() => g.scrivi(base({ gravita: 'grave' as never })), /Gravità/)
  assert.throws(() => g.scrivi(base({ a: ['P 2'] })), /persona/)
  assert.throws(() => g.scrivi(base({ dati: { x: {} as never } })), /semplici/)
  assert.throws(() => g.scrivi(base({ dati: { x: 'a'.repeat(3000) } })), /lunghi/)
  assert.throws(() => g.scriviTanti([base(), base({ genere: '' })]), /Genere/)
  assert.deepEqual(g.conti(), { fatti: 0, annullati: 0, conoscenze: 0 })
  assert.throws(() => g.fatto('X-1'), /Codice di fatto/)
  assert.throws(() => g.impara('P-1', 'FT-7', 0, 'voci'), /sconosciuto/)
  assert.throws(() => g.conosciuti(undefined as never), /persona non valido: undefined/)
  assert.throws(() => g.conosce('P 1', 'FT-1'), /persona non valido/)
  g.chiudi()
})

test('cercare: per persona, ruolo, genere e tempo, i più recenti prima', () => {
  const g = new Giornale(':memory:')
  g.scriviTanti([base({ quando: 10 }), base({ genere: 'lavoro', chi: ['P-2'], a: [], testimoni: [], quando: 20 }), base({ genere: 'favore', chi: ['P-3'], a: ['P-1'], testimoni: [], quando: 30 })])
  assert.deepEqual(g.leggi().map((f) => f.codice), ['FT-3', 'FT-2', 'FT-1'])
  assert.deepEqual(g.leggi({ persona: 'P-1' }).map((f) => f.codice), ['FT-3', 'FT-1'])
  assert.deepEqual(g.leggi({ persona: 'P-1', ruolo: 'a' }).map((f) => f.codice), ['FT-3'])
  assert.deepEqual(g.leggi({ generi: ['lavoro', 'favore'] }).map((f) => f.codice), ['FT-3', 'FT-2'])
  assert.deepEqual(g.leggi({ dal: 15, al: 30 }).map((f) => f.codice), ['FT-2'])
  assert.deepEqual(g.leggi({ limite: 1 }).map((f) => f.codice), ['FT-3'])
  assert.deepEqual(g.conosciuti('P-3').map((f) => f.codice), ['FT-3', 'FT-1'])
  g.chiudi()
})

test('ascoltare: solo i generi chiesti, e chi sbaglia non ferma gli altri', () => {
  const g = new Giornale(':memory:')
  const visti: string[] = []
  g.ascolta('rotto', '*', () => { throw new Error('guasto') })
  const smetti = g.ascolta('relazioni', ['offesa'], (f, cosa) => visti.push(`${f.codice}:${cosa}`))
  g.scrivi(base())
  g.scrivi(base({ genere: 'lavoro' }))
  g.annulla('FT-1', 'sbagliato')
  smetti()
  g.scrivi(base())
  assert.deepEqual(visti, ['FT-1:scritto', 'FT-1:annullato'])
  assert.equal(g.errori().length, 4, 'tre scritture e un annullo')
  assert.equal(g.errori()[0].chi, 'rotto')
  g.chiudi()
})

test('annullare: il fatto resta scritto ma nessuno lo conta e nessuno lo sa', () => {
  const g = new Giornale(':memory:')
  g.scrivi(base())
  const f = g.annulla('FT-1', 'ritocco del master')
  assert.equal(f.annullato, true)
  assert.equal(g.conosce('P-1', 'FT-1'), false)
  assert.deepEqual(g.leggi(), [])
  assert.equal(g.leggi({ annullati: true }).length, 1)
  assert.throws(() => g.annulla('FT-1', 'di nuovo'), /già annullato/)
  assert.deepEqual(g.conti(), { fatti: 1, annullati: 1, conoscenze: 3 })
  g.scrivi(base({ da: 'altro' }))
  assert.deepEqual(g.conti('prova'), { fatti: 1, annullati: 1, conoscenze: 6 })
  assert.deepEqual(g.conti('altro'), { fatti: 1, annullati: 0, conoscenze: 6 })
  g.chiudi()
})

test('conosciuti: salta gli annullati anche quando sono tanti, e mette insieme presenti e saputi dopo', () => {
  const g = new Giornale(':memory:')
  for (let i = 1; i <= 60; i++) g.scrivi(base({ quando: i }))
  for (let i = 11; i <= 60; i++) g.annulla(`FT-${i}`, 'prova')
  assert.deepEqual(g.conosciuti('P-1', 3).map((f) => f.codice), ['FT-10', 'FT-9', 'FT-8'])
  const x = g.scrivi(base({ chi: ['P-7'], a: [], testimoni: [], quando: 5 }))
  g.impara('P-1', x.codice, 100, 'voci')
  assert.deepEqual(g.conosciuti('P-1', 2).map((f) => f.codice), [x.codice, 'FT-10'], 'conta quando l\'ha saputo')
  g.chiudi()
})

test('riassumere i lievi sbiaditi: restano i conteggi per persona e mese, i seri, i salvati e quelli del master', () => {
  const g = new Giornale(':memory:')
  g.scrivi(base({ gravita: 'lieve', genere: 'saluto', quando: 10 }))
  g.scrivi(base({ gravita: 'lieve', genere: 'saluto', quando: 20, testimoni: [] }))
  g.scrivi(base({ gravita: 'serio', quando: 30 }))
  g.scrivi(base({ gravita: 'lieve', genere: 'ritocco', quando: 40 }))
  g.scrivi(base({ gravita: 'lieve', genere: 'saluto', quando: 50, origine: 'master' }))
  g.scrivi(base({ gravita: 'lieve', genere: 'saluto', quando: 60, da: 'altro' }))
  g.annulla('FT-6', 'prova')
  g.scrivi(base({ gravita: 'lieve', genere: 'saluto', quando: MESE + 10 }))
  g.impara('P-9', 'FT-1', 15, 'voci')
  const v = g.versione
  assert.deepEqual(g.riassumi(MESE, ['ritocco']), { prova: { fatti: 2, annullati: 0 }, altro: { fatti: 1, annullati: 1 } })
  assert.ok(g.versione > v)
  assert.deepEqual(g.leggi({ annullati: true }).map((f) => f.codice), ['FT-7', 'FT-5', 'FT-4', 'FT-3'])
  assert.equal(g.conosce('P-9', 'FT-1'), false)
  assert.deepEqual(g.riassunti('P-1'), [{ mese: 0, genere: 'saluto', ruolo: 'chi', quanti: 2 }])
  assert.deepEqual(g.riassunti('P-3'), [{ mese: 0, genere: 'saluto', ruolo: 'testimone', quanti: 1 }])
  assert.deepEqual(g.riassunti('P-1', 1), [])
  assert.deepEqual(g.riassumi(MESE, ['ritocco']), {}, 'la seconda volta non c\'è niente da fare')
  assert.throws(() => g.annulla('FT-1', 'troppo tardi'), /inesistente/)
  assert.equal(g.scrivi(base()).codice, 'FT-8', 'i codici non si riusano')
  g.chiudi()
})

test('travaso delle righe nuove all\'archivio: letture, conoscenze, annulli e riassunti non cambiano', () => {
  const g = new Giornale(':memory:')
  const fatti = g.scriviTanti(Array.from({ length: 40 }, (_, i) => base({ quando: i * 15, chi: [`P-${i % 5}`], a: [`P-${(i + 1) % 5}`], testimoni: [`P-${(i + 2) % 5}`], segreto: i % 7 === 0, gravita: 'lieve' })))
  g.annulla(fatti[3].codice, 'prova')
  const foto = () => JSON.stringify([g.leggi({ persona: 'P-1' }), g.conosciuti('P-2', 10), g.conosciuti('P-2', 10, 'P-3'), g.conosce('P-0', fatti[0].codice), g.conti()])
  const prima = foto()
  g.travasa()
  assert.equal(foto(), prima)
  // metà nuove e metà in archivio, lette insieme
  const n1 = g.leggi({ persona: 'P-1' }).length
  g.scriviTanti(Array.from({ length: 10 }, (_, i) => base({ quando: 1000 + i, chi: ['P-1'], a: ['P-2'], testimoni: [] })))
  assert.equal(g.leggi({ persona: 'P-1' }).length, n1 + 10)
  assert.equal(g.leggi({ persona: 'P-1', limite: 5 })[0].quando, 1009)
  const r = g.riassumi(2000)
  assert.ok(r.prova.fatti > 0)
  // i lievi riassunti spariscono da tutte e due le tabelle; restano i 10 senza gravità
  assert.deepEqual(g.leggi({ persona: 'P-1', annullati: true }).map((f) => f.quando).sort((x, y) => x - y), Array.from({ length: 10 }, (_, i) => 1000 + i))
  g.chiudi()
})

test('letture leggere: stessi fatti di leggi() senza dati, poi interi solo quelli scelti', () => {
  const g = new Giornale(':memory:')
  const scritti = g.scriviTanti(Array.from({ length: 30 }, (_, i) => base({ quando: i * 15, chi: [`P-${i % 3}`], a: [`P-${(i + 1) % 3}`], testimoni: [], dati: { n: i } })))
  g.annulla(scritti[3].codice, 'prova')
  g.travasa()
  g.scriviTanti([base({ quando: 1000, chi: ['P-0'], a: ['P-1'], testimoni: ['P-2'] })])
  for (const filtro of [{ persona: 'P-0' }, { persona: 'P-0', ruolo: 'chi' as const }, { persona: 'P-1', dal: 100, al: 300 }, { persona: 'P-2', limite: 4 }]) {
    const interi = g.leggi(filtro), leggeri = g.leggeri(filtro)
    assert.deepEqual(leggeri.map((f) => f.codice), interi.map((f) => f.codice))
    assert.deepEqual(leggeri.map(({ codice, chi, a, testimoni, quando }) => ({ codice, chi, a, testimoni, quando })), interi.map(({ codice, chi, a, testimoni, quando }) => ({ codice, chi, a, testimoni, quando })))
  }
  const scelti = g.leggeri({ persona: 'P-0' }).filter((_, i) => i % 2 === 0).map((f) => f.codice)
  assert.deepEqual(g.fatti([...scelti, 'FT-99999']).map((f) => f.codice), scelti)
  assert.equal(g.fatti([scritti[5].codice])[0].dati.n, 5)
  g.chiudi()
})

test('il file del giornale resta: si riapre con gli stessi fatti', () => {
  const file = fileDelGiornale(radice, 'riapri')
  const g = new Giornale(file)
  g.scrivi(base())
  g.chiudi()
  assert.ok(existsSync(file))
  const h = new Giornale(file)
  assert.equal(h.fatto('FT-1')?.genere, 'offesa')
  assert.equal(h.scrivi(base()).codice, 'FT-2')
  h.chiudi()
})

test('sul banco: sonde verdi, stesso seme stesso giornale, seme diverso giornale diverso', () => {
  let n = 0
  const giro = (seme: number) => gira({ dati: radice, campagna: `banco-${++n}`, ricetta: SCALE['50'], seme, scatti: 30, motori: [motoreGiornale()] })
  const a = giro(5), b = giro(5), c = giro(6)
  assert.deepEqual(a.problemi, [])
  assert.equal(a.impronta, b.impronta)
  assert.notEqual(a.impronta, c.impronta)
  const gen = a.distribuzioni.giornale.generi
  assert.equal(Object.values(gen).reduce((x, y) => x + y, 0), 30 * 3, 'tre fatti per scatto a 50 abitanti')
  assert.ok(gen.saluto > (gen.tradimento ?? 0), 'i pesi del catalogo contano')
})
