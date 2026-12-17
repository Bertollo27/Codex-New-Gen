// LE PROVE DELLE MOSSE (capannone, motore politico, tappa 5): una a settimana per fazione attiva, scelte secondo le
// attitudini, le grosse con card, esiti dal seme pesati dalle risorse, effetti nati dalla mossa e annullati con lei,
// assassinio che passa dai governi (i legati alla storia scompaiono), profilo Fermo spento, catalogo coerente.

import { test } from 'node:test'
import assert from 'node:assert/strict'
import { Giornale } from '../motori/giornale/giornale.ts'
import { Politica } from '../motori/politica/politica.ts'
import { Governi } from '../motori/politica/governi.ts'
import { Influenza } from '../motori/politica/influenza.ts'
import { Mosse, type Catalogo } from '../motori/politica/mosse.ts'
import CATALOGO from '../motori/politica/mosse.json' with { type: 'json' }
import RELAZIONI from '../motori/relazioni/catalogo.json' with { type: 'json' }

const SETTIMANA = 7 * 1440
const AREE = ['A-CITTA', 'A-PORTO']
function mondo(o: { seme?: number; legati?: string[]; regole?: Record<string, unknown> } = {}) {
  const g = new Giornale(':memory:')
  const regole = { 'mosse.acceso': true, 'mosse.rotazione': false, ...(o.regole ?? {}) }
  const p = new Politica(g, { regole: () => regole })
  const legati = new Set(o.legati ?? [])
  const gv = new Governi(p, { legatoAStoria: (x) => legati.has(x) })
  const inf = new Influenza(p, { padre: (a) => (a === 'A-PORTO' ? 'A-CITTA' : null) })
  for (const [fz, nome, capo] of [['FZ-RE', 'Corona', 'P-re'], ['FZ-GILDA', 'Gilda', 'P-gilda'], ['FZ-OMBRE', 'Ombre', 'P-ombra'], ['FZ-TEMPIO', 'Tempio', 'P-prete']]) {
    p.fonda({ codice: fz, nome, tipo: 'prova' }, 0)
    p.entra(capo, fz, 'capo', 0)
    p.entra(`${capo}-2`, fz, 'membro', 0)
  }
  gv.istituisci({ area: 'A-CITTA', forma: 'monarchia', origineForma: 'libera', successione: 'ereditaria', fazione: 'FZ-RE', cariche: [{ id: 're', nome: 'Re', reggente: true }] }, 0)
  gv.nomina('A-CITTA', 're', 'P-re', 0)
  inf.semina('A-CITTA', [{ fazione: 'FZ-RE', governa: true }, { fazione: 'FZ-GILDA' }, { fazione: 'FZ-OMBRE' }, { fazione: 'FZ-TEMPIO' }], 0, 5)
  const mo = new Mosse(p, { influenza: inf, governi: gv, seme: o.seme ?? 3, aree: () => AREE })
  return { g, p, gv, inf, mo }
}

test('catalogo: tante mosse, ogni attitudine ne ha almeno tre, i fatti esistono nel catalogo delle relazioni', () => {
  const c = CATALOGO as Catalogo
  assert.ok(c.mosse.length >= 30)
  const generi = new Set(RELAZIONI.generi.map((x) => x.id))
  for (const a of c.attitudini) assert.ok(c.mosse.filter((m) => m.attitudini.includes(a.id)).length >= 3, a.id)
  for (const m of c.mosse) {
    for (const a of m.attitudini) assert.ok(c.attitudini.some((x) => x.id === a), `${m.id}: ${a}`)
    for (const f of [m.effetti.fatto, m.effetti.fattoSeScoperta]) if (f) assert.ok(generi.has(f), `${m.id}: ${f}`)
    assert.ok(m.riuscita > 0 && m.riuscita < 1)
    // impatto moderato per cominciare (Nico 17/12)
    for (const k of ['influenza', 'influenzaBersaglio', 'ricchezza', 'forza', 'ricchezzaBersaglio', 'forzaBersaglio'] as const) assert.ok(Math.abs(m.effetti[k] ?? 0) <= 8, `${m.id}.${k}`)
  }
  assert.ok(c.mosse.some((m) => m.id === 'assassinio' && m.grossa && m.segreta))
})

test('una mossa a settimana per fazione attiva; la stessa settimana non si rifà; stesso seme, stesse mosse', () => {
  const a = mondo(), b = mondo()
  const e = a.mo.settimana(0)!
  assert.equal(e.mosse + e.proposte, 4)
  assert.equal(a.mo.settimana(100), null)
  b.mo.settimana(0)
  assert.deepEqual(a.mo.fatte().map((x) => [x.fazione, x.mossa, x.esito]), b.mo.fatte().map((x) => [x.fazione, x.mossa, x.esito]))
  const e2 = a.mo.settimana(SETTIMANA)!
  assert.equal(e2.settimana, 1)
  // le mosse seguono le attitudini: le affini pesano 8 volte le altre
  let affini = 0, tutte = 0
  for (let s = 2; s < 30; s++) { a.mo.settimana(s * SETTIMANA) }
  for (const m of a.mo.fatte()) { tutte++; if (a.mo.catalogo.mosse.find((x) => x.id === m.mossa)!.attitudini.some((t) => a.mo.attitudini(m.fazione).includes(t))) affini++ }
  assert.ok(affini / tutte > 0.6, `${affini} su ${tutte}`)
})

test('attitudini: dal seme due diverse, oppure quelle scritte da storia o master', () => {
  const { mo } = mondo()
  const [x, y] = mo.attitudini('FZ-GILDA')
  assert.notEqual(x, y)
  mo.imposta('FZ-GILDA', ['mercantile'], 5)
  assert.deepEqual(mo.attitudini('FZ-GILDA'), ['mercantile'])
  assert.throws(() => mo.imposta('FZ-GILDA', ['golosa'], 6), /sconosciuta/)
})

test('assassinio: grosso, quindi proposta; confermato e riuscito il capo rivale muore (o scompare se legato alla storia); annullato torna vivo', () => {
  // un catalogo con la sola mossa d'assassinio, sicura, per vedere la strada intera
  let provati = 0
  for (const legati of [[], ['P-re', 'P-gilda', 'P-ombra', 'P-prete']]) {
    const { g, gv, mo, p } = mondo({ legati })
    const solo: Catalogo = { attitudini: mo.catalogo.attitudini, mosse: [{ ...mo.catalogo.mosse.find((m) => m.id === 'assassinio')!, riuscita: 0.99, richiede: {} }] }
    const m2 = new Mosse(p, { influenza: new Influenza(p), governi: gv, seme: 3, aree: () => AREE, catalogo: solo, da: 'mosse-prova' })
    for (const f of ['FZ-RE', 'FZ-GILDA', 'FZ-OMBRE', 'FZ-TEMPIO']) m2.imposta(f, ['spietata'], 0)
    mo.chiudi()
    const e = m2.settimana(0)!
    assert.equal(e.proposte, 4)
    assert.equal(e.mosse, 0)
    const pr = m2.proposte()[0]
    assert.ok(pr.bersaglio && pr.probabilita > 0)
    const vittima = pr.bersaglio!
    const mossa = m2.conferma(pr.codice, 50)
    if (mossa.dati.esito !== 'riuscita') continue
    provati++
    assert.equal(gv.vivo(vittima), legati.length > 0, legati.length ? 'il legato alla storia scompare, non muore' : 'il capo muore')
    // l'uccisione è un fatto segreto della fazione verso la vittima
    assert.ok(g.leggi({ generi: ['uccisione'], limite: 5 }).some((f) => f.chi[0] === pr.fazione && f.a[0] === vittima && f.segreto))
    g.annulla(mossa.codice, 'prova')
    assert.equal(gv.vivo(vittima), true)
    assert.equal(g.leggi({ generi: ['uccisione'], limite: 5 }).length, 0)
  }
  assert.equal(provati, 2, 'tutte e due le strade (morte e scomparsa) provate')
})

test('effetti nati dalla mossa: influenza e risorse si annullano con lei; annullata la settimana non si rifà', () => {
  const { g, mo, inf } = mondo({ seme: 8 })
  const prima = AREE.flatMap((a) => ['FZ-RE', 'FZ-GILDA', 'FZ-OMBRE', 'FZ-TEMPIO'].map((f) => inf.valore(f, a)))
  const risorsePrima = ['FZ-RE', 'FZ-GILDA', 'FZ-OMBRE', 'FZ-TEMPIO'].map((f) => [mo.risorsa(f, 'ricchezza'), mo.risorsa(f, 'forza')])
  for (let s = 0; s < 6; s++) mo.settimana(s * SETTIMANA)
  for (const pr of mo.proposte()) mo.conferma(pr.codice, 6 * SETTIMANA)
  assert.ok(mo.fatte().length > 10)
  for (const s of g.leggi({ generi: ['mosse-settimana'], limite: 10 })) g.annulla(s.codice, 'prova')
  assert.deepEqual(AREE.flatMap((a) => ['FZ-RE', 'FZ-GILDA', 'FZ-OMBRE', 'FZ-TEMPIO'].map((f) => inf.valore(f, a))), prima)
  assert.deepEqual(['FZ-RE', 'FZ-GILDA', 'FZ-OMBRE', 'FZ-TEMPIO'].map((f) => [mo.risorsa(f, 'ricchezza'), mo.risorsa(f, 'forza')]), risorsePrima)
  assert.equal(mo.fatte().length, 0)
  assert.equal(mo.settimana(SETTIMANA), null)
})

test('probabilità: dal catalogo, spostata dalle risorse, sempre fra 0,1 e 0,9; profilo Fermo spento', () => {
  const { mo } = mondo()
  const m = mo.catalogo.mosse.find((x) => x.id === 'intimidire')!
  mo.fissa('FZ-OMBRE', 'forza', 100, 0)
  mo.fissa('FZ-RE', 'forza', 0, 0)
  assert.equal(mo.probabilita('FZ-OMBRE', m, 'FZ-RE', 'A-CITTA'), 0.9)
  assert.equal(mo.probabilita('FZ-RE', m, 'FZ-OMBRE', 'A-CITTA'), 0.1)
  const fermo = mondo({ regole: { 'mosse.acceso': false } })
  assert.equal(fermo.mo.settimana(0), null)
})

test('a rotazione (di base): ogni fazione muove nel suo giorno, una volta a settimana, e il lavoro si spalma sui giorni', () => {
  const { mo, g } = mondo({ regole: { 'mosse.rotazione': true } })
  const perGiorno: number[] = []
  for (let gg = 0; gg < 7; gg++) {
    const e = mo.settimana(gg * 1440 + 30)
    perGiorno.push(e ? e.mosse + e.proposte : 0)
    assert.equal(mo.settimana(gg * 1440 + 60), null, 'due volte lo stesso giorno non fa niente')
  }
  assert.equal(perGiorno.reduce((a, b) => a + b, 0), 4, 'una mossa per fazione nella settimana')
  assert.ok(Math.max(...perGiorno) < 4, `non tutte lo stesso giorno: ${perGiorno}`)
  assert.equal(g.leggi({ generi: ['mosse-settimana'] }).length, 1)
  // un salto di tempo dentro la settimana recupera chi non ha ancora mosso
  const { mo: m2 } = mondo({ regole: { 'mosse.rotazione': true } })
  const e = m2.settimana(6 * 1440)!
  assert.equal(e.mosse + e.proposte, 4)
})
