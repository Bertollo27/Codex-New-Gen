// LE PROVE DELLE CASATE (capannone, motore politico, tappa 3): prima storia e lore, il seme genera ciò che manca;
// avi per rilievo (3 e 1 generazioni) e avi aperti al bisogno sempre uguali; linea di successione per regola; erede del
// capo alla morte e titolo che passa; matrimoni con alleanza; rango sociale sopra i mestieri; Annulla di tutta la
// generazione; legami di famiglia pesati dalle relazioni.

import { test } from 'node:test'
import assert from 'node:assert/strict'
import { Giornale } from '../motori/giornale/giornale.ts'
import { Politica } from '../motori/politica/politica.ts'
import { Governi } from '../motori/politica/governi.ts'
import { Casate } from '../motori/politica/casate.ts'
import { Relazioni } from '../motori/relazioni/relazioni.ts'
import type { CasataNota, PersonaNota } from '../forme/casate.ts'

const PAROLE = { titoli: ['duca', 'conte', 'barone', 'cavaliere'], nomiCasata: ['Alberi', 'Corvi', 'Fonti', 'Lame', 'Torri'], nomi: { m: ['Aldo', 'Bruno', 'Carlo'], f: ['Anna', 'Bice', 'Clara'] } }

/** Una famiglia di prova: padre, madre, due figli adulti (maschio più giovane, femmina più vecchia), un ragazzino, un fratello del padre. */
function famiglia(pre: string): PersonaNota[] {
  return [
    { codice: `${pre}-padre`, sesso: 'm', anno: -50 },
    { codice: `${pre}-madre`, sesso: 'f', anno: -47 },
    { codice: `${pre}-figlia`, sesso: 'f', anno: -25 },
    { codice: `${pre}-figlio`, sesso: 'm', anno: -22 },
    { codice: `${pre}-piccolo`, sesso: 'm', anno: -10 },
    { codice: `${pre}-zio`, sesso: 'm', anno: -45 },
  ]
}

function mondo(seme = 7, note: CasataNota[] = [], famiglie = [famiglia('A'), famiglia('B'), famiglia('C')], abitanti = 1000) {
  const g = new Giornale(':memory:')
  const p = new Politica(g)
  let cs: Casate | null = null
  const gv = new Governi(p, { linea: (x) => cs!.linea(x), erede: (fz, d, v) => cs!.erede(fz, d, v) })
  cs = new Casate(p, { seme, parole: PAROLE, rangoCariche: (x) => (gv.caricheDi(x).length ? 9 : 0) })
  const fatte = cs.genera('A-REGNO', { abitanti, note, famiglie })
  return { g, p, gv, cs, fatte }
}

test('prima storia e lore, poi il seme genera le casate che mancano (con le voci vuote)', () => {
  const note: CasataNota[] = [
    { origine: 'lore', nome: 'Casa del Lago', persone: [{ codice: 'L-1', sesso: 'f', anno: -40 }] },
    { origine: 'storia', codice: 'FZ-ROSSI', nome: 'Rossi', rilievo: 'minore', titolo: 'barone', motto: 'Sempre avanti', feudo: 'A-COLLE', capo: 'R-1',
      persone: [{ codice: 'R-1', sesso: 'm', anno: -60 }, { codice: 'R-2', sesso: 'm', anno: -30, genitori: ['R-1'] }] },
  ]
  const { cs, fatte, p } = mondo(7, note)
  // 1000 abitanti / 250 = 4 casate: le due note (storia prima) e due dal seme con le famiglie del mondo
  assert.deepEqual(fatte.map((c) => c.origine), ['storia', 'lore', 'seme', 'seme'])
  const rossi = cs.casata('FZ-ROSSI')!
  assert.equal(rossi.nome, 'Rossi')
  assert.equal(rossi.titolo, 'barone')
  assert.equal(rossi.motto, 'Sempre avanti')
  assert.equal(rossi.feudo, 'A-COLLE')
  assert.equal(rossi.rilievo, 'minore')
  assert.ok(rossi.colori.includes(' e '), 'i colori li mette il seme')
  assert.equal(p.capo('FZ-ROSSI')!.persona, 'R-1')
  assert.deepEqual(cs.ramo('R-2')!.genitori.filter((x) => x === 'R-1'), ['R-1'])
  const lago = fatte[1]
  assert.match(lago.codice, /^FZ-CS-/)
  assert.equal(p.capo(lago.codice)!.persona, 'L-1')
  // le casate del seme prendono un nome dalla lista del pacchetto, tutte diverse
  const nomi = fatte.map((c) => c.nome)
  assert.equal(new Set(nomi).size, nomi.length)
  for (const c of fatte.slice(2)) assert.ok(PAROLE.nomiCasata.includes(c.nome))
  // stesso seme, stessa generazione; un'altra chiamata non rifà niente
  const b = mondo(7, note)
  assert.deepEqual(b.cs.casate().map((c) => [c.codice, c.nome, c.titolo, c.motto, c.colori]), cs.casate().map((c) => [c.codice, c.nome, c.titolo, c.motto, c.colori]))
  assert.equal(cs.genera('A-REGNO', { abitanti: 5000, famiglie: [famiglia('Z')] }).length, 4)
})

test('avi: 3 generazioni per le maggiori, 1 per le minori, morti prima della campagna; un avo noto prende il suo posto', () => {
  const note: CasataNota[] = [{ origine: 'storia', codice: 'FZ-M', nome: 'Maggiori', rilievo: 'maggiore', persone: famiglia('M'), avi: [{ nome: 'Ugo il Vecchio', figlio: 'M-padre', sesso: 'm', impresa: 'fondò la casata' }] },
    { origine: 'storia', codice: 'FZ-N', nome: 'Minori', rilievo: 'minore', persone: famiglia('N') }]
  const { cs } = mondo(3, note, [])
  const avi = (c: string) => cs.albero(c).filter((r) => r.storico)
  const m = avi('FZ-M'), n = cs.albero('FZ-N').filter((r) => r.storico)
  // maggiore: 3 coppie lungo la linea (+ forse un cadetto); minore: i due genitori del capo
  // la linea del capo risale di 3 generazioni (padre, nonno, bisnonno), il bisnonno non ha genitori finché non si apre
  let avo = cs.ramo('M-padre')!
  for (let i = 0; i < 3; i++) avo = cs.ramo(avo.genitori.map((x) => cs.ramo(x)!).find((r) => r.casata === 'FZ-M')!.persona)!
  assert.equal(avo.genitori.length, 0)
  assert.ok([3, 4].includes(m.filter((r) => r.casata === 'FZ-M').length), 'tre avi di sangue, più forse un cadetto')
  // ogni avo è nato prima dei suoi figli
  for (const r of cs.albero('FZ-M')) for (const f of r.figli) assert.ok(cs.ramo(f)!.nato - r.nato >= 18, `${r.persona} (${r.nato}) padre di ${f} (${cs.ramo(f)!.nato})`)
  assert.equal(n.filter((r) => r.casata === 'FZ-N').length, 1)
  const genN = cs.ramo('N-padre')!.genitori
  assert.equal(genN.length, 2)
  for (const r of [...m, ...n]) assert.ok(r.morto !== null && r.morto < 0 && r.morto >= r.nato + 18 - 85, `${r.persona} morto ${r.morto} nato ${r.nato}`)
  // l'avo noto è il padre del capo, col suo nome e la sua impresa
  const padre = cs.ramo('M-padre')!.genitori.map((x) => cs.ramo(x)!).find((r) => r.sesso === 'm')!
  assert.equal(padre.nome, 'Ugo il Vecchio')
  assert.equal(padre.impresa, 'fondò la casata')
  assert.equal(padre.casata, 'FZ-M')
  // lo zio (fratello del capo) è figlio degli stessi avi
  assert.deepEqual([...cs.ramo('M-zio')!.genitori].sort(), [...cs.ramo('M-padre')!.genitori].sort())
  // aprire un avo in cima: due genitori, sempre gli stessi; riaprirlo non rifà niente
  const cima = cs.albero('FZ-N').filter((r) => r.storico && r.casata === 'FZ-N')[0]
  const su = cs.apriAvo(cima.persona)
  assert.equal(su.length, 2)
  assert.deepEqual(cs.apriAvo(cima.persona), su)
  const altro = mondo(3, note, [])
  assert.deepEqual(altro.cs.apriAvo(cima.persona), su)
  assert.equal(altro.cs.ramo(su[0])!.nato, cs.ramo(su[0])!.nato)
  assert.throws(() => cs.apriAvo('N-padre'), /non è un avo/)
})

test('linea di successione: maschile mette i figli prima delle figlie, assoluta il più vecchio; poi i fratelli; mai gli avi', () => {
  const maschile = mondo(1, [{ origine: 'storia', codice: 'FZ-X', nome: 'X', linea: 'maschile', persone: famiglia('X') }], [])
  assert.deepEqual(maschile.cs.linea('X-padre'), ['X-figlio', 'X-piccolo', 'X-figlia', 'X-zio'])
  const assoluta = mondo(1, [{ origine: 'storia', codice: 'FZ-X', nome: 'X', linea: 'assoluta', persone: famiglia('X') }], [])
  assert.deepEqual(assoluta.cs.linea('X-padre'), ['X-figlia', 'X-figlio', 'X-piccolo', 'X-zio'])
  // il capo e i suoi: coniuge e figli adulti dignitari, il ragazzino membro
  const p = maschile.p
  assert.equal(p.capo('FZ-X')!.persona, 'X-padre')
  assert.equal(p.rango('X-madre', 'FZ-X'), 'dignitario')
  assert.equal(p.rango('X-figlio', 'FZ-X'), 'dignitario')
  assert.equal(p.rango('X-piccolo', 'FZ-X'), 'membro')
})

test('morto il capo, la casata passa al primo vivo della linea, col titolo; il governo ereditario segue la stessa linea', () => {
  const { g, p, gv, cs } = mondo(1, [{ origine: 'storia', codice: 'FZ-X', nome: 'X', titolo: 'conte', persone: famiglia('X') }], [])
  gv.istituisci({ area: 'A-REGNO', forma: 'contea', origineForma: 'campagna', successione: 'ereditaria', fazione: 'FZ-X', cariche: [{ id: 'conte', nome: 'Conte', reggente: true, rango: 9 }] }, 0)
  gv.nomina('A-REGNO', 'conte', 'X-padre', 0)
  assert.deepEqual(cs.titoliDi('X-padre'), ['conte'])
  const morte = g.scrivi({ genere: 'morte', chi: ['X-padre'], quando: 100, origine: 'banco', da: 'prova', dati: { storia: true } })
  assert.equal(p.capo('FZ-X')!.persona, 'X-figlio')
  assert.deepEqual(cs.titoliDi('X-figlio'), ['conte'])
  assert.equal(gv.titolare('A-REGNO', 'conte').persona, 'X-figlio')
  // morto anche lui: il ragazzino (maschile), non la sorella
  g.scrivi({ genere: 'morte', chi: ['X-figlio'], quando: 200, origine: 'banco', da: 'prova', dati: { storia: true } })
  assert.equal(p.capo('FZ-X')!.persona, 'X-piccolo')
  // annullata la prima morte, il padre torna vivo e capo; chi era capo nel frattempo torna dignitario (un capo solo)
  g.annulla(morte.codice, 'prova')
  assert.equal(gv.vivo('X-padre'), true)
  assert.equal(p.capo('FZ-X')!.persona, 'X-padre')
  assert.equal(p.membri('FZ-X').filter((m) => m.rango === 'capo').length, 1)
  assert.equal(p.rango('X-piccolo', 'FZ-X'), 'dignitario')
  assert.deepEqual(cs.titoliDi('X-padre'), ['conte'])
})

test('rango sociale: il titolo sta sopra il mestiere, la carica conta finché la tieni, vince il più alto', () => {
  const { cs, gv } = mondo(1, [{ origine: 'storia', codice: 'FZ-X', nome: 'X', titolo: 'conte', persone: famiglia('X') }], [])
  assert.deepEqual(cs.rangoSociale('P-contadino', 2), { rango: 2, perche: 'mestiere' })
  assert.equal(cs.rangoSociale('X-piccolo', 3).rango, 6) // nobile senza titolo
  assert.equal(cs.rangoSociale('X-padre', 5).rango, 6 + 3) // conte: secondo dei quattro titoli
  cs.concedi('X-zio', 'duca', 10)
  assert.equal(cs.rangoSociale('X-zio').rango, 6 + 4)
  gv.istituisci({ area: 'A-REGNO', forma: 'contea', origineForma: 'campagna', successione: 'nomina', fazione: 'FZ-X', cariche: [{ id: 'giudice', nome: 'Giudice', reggente: true, rango: 9 }] }, 0)
  gv.nomina('A-REGNO', 'giudice', 'P-contadino', 0)
  assert.deepEqual(cs.rangoSociale('P-contadino', 2), { rango: 9, perche: 'carica' })
})

test('matrimonio fra casate: coniugi e alleanza; annullato, spariscono tutti e due', () => {
  const { g, cs, fatte } = mondo(5)
  const [a, b] = fatte
  const sposoA = cs.albero(a.codice).find((r) => !r.storico && !r.coniugi.length)!.persona
  const sposoB = cs.albero(b.codice).find((r) => !r.storico && !r.coniugi.length)!.persona
  const m = cs.sposa(sposoA, sposoB, 500)
  assert.ok(cs.ramo(sposoA)!.coniugi.includes(sposoB))
  assert.equal(cs.alleate(a.codice, b.codice), true)
  assert.throws(() => cs.sposa(sposoA, sposoB, 600), /già sposati/)
  g.annulla(m.codice, 'prova')
  assert.equal(cs.ramo(sposoA)!.coniugi.includes(sposoB), false)
  assert.equal(cs.alleate(a.codice, b.codice), false)
})

test('annullare il fatto della casata annulla tutta la generazione: fazione, membri, albero', () => {
  const { g, p, cs, fatte } = mondo(9)
  const c = fatte[0]
  assert.ok(p.membri(c.codice).length > 0)
  g.annulla(c.fatto, 'prova')
  assert.equal(cs.casata(c.codice), null)
  assert.equal(p.fazione(c.codice), null)
  assert.equal(cs.albero(c.codice).length, 0)
  assert.equal(cs.casate().length, fatte.length - 1)
})

test('i legami di famiglia pesano sulle relazioni: un torto al figlio pesa sul padre, non su un estraneo', () => {
  const { g } = mondo(1, [{ origine: 'storia', codice: 'FZ-X', nome: 'X', persone: famiglia('X') }], [])
  const r = new Relazioni(g)
  g.scrivi({ genere: 'insulto', chi: ['P-villano'], a: ['X-figlio'], testimoni: ['X-padre', 'P-estraneo'], gravita: 'lieve', quando: 10, origine: 'banco', da: 'prova' })
  assert.ok(r.stimaVerso('X-padre', 'P-villano', 20).punti < 0)
  assert.equal(r.stimaVerso('P-estraneo', 'P-villano', 20).punti, 0)
  r.chiudi()
})

test('casate vive: una volta per stagione nascite e morti piccole da sole, morte del capo e matrimoni con card; Annulla della stagione', () => {
  const famiglie = [famiglia('A'), famiglia('B'), famiglia('C'), famiglia('D')]
  // coppie fertili (nascite), zii vecchi (morti che partono da sole), una casata col capo vecchio (proposta), figli liberi
  for (const [i, f] of famiglie.entries()) { f[1].anno = -42; f.push({ codice: `${'ABCD'[i]}-nonna`, sesso: 'f', anno: -82 }) }
  famiglie[2][0].anno = -80; famiglie[2][1].anno = -72
  const { g, p, gv, cs } = mondo(11, [], famiglie)
  // regole spinte per vedere tutto in una stagione (le tarature vere stanno nel profilo)
  ;(p as unknown as { regole: () => Record<string, unknown> }).regole = () => ({ 'casate.vive.nascita': 1, 'casate.vive.morte': 1, 'casate.vive.matrimonio': 1 })
  const nuove: string[] = []
  const mondoVivo = { vivo: (x: string) => gv.vivo(x), nuovaPersona: (chiave: string) => { const c = `N-${nuove.length + 1}`; nuove.push(chiave); return c } }
  const e = cs.stagione(0, mondoVivo)!
  assert.ok(e.nati > 0, 'nasce qualcuno')
  assert.ok(e.morti > 0, 'muore qualche vecchio che non è capo')
  const pr = cs.proposte()
  assert.ok(pr.some((x) => x.tipo === 'morte') && pr.some((x) => x.tipo === 'matrimonio'))
  // la morte del capo non è ancora avvenuta: è una proposta
  const mc = pr.find((x) => x.tipo === 'morte')!
  assert.equal(gv.vivo(mc.persone[0]), true)
  assert.equal(p.capo(mc.casata)!.persona, mc.persone[0])
  // il neonato è nell'albero, figlio di una coppia della casata, membro
  const nato = cs.ramo('N-1')!
  assert.equal(nato.genitori.length, 2)
  assert.equal(p.rango('N-1', nato.casata!), 'membro')
  // la stessa stagione non si rifà
  assert.equal(cs.stagione(10, mondoVivo), null)
  // il master conferma la morte del capo: passa al primo della linea
  const linea = cs.linea(mc.persone[0]).filter((x) => gv.vivo(x))
  cs.conferma(mc.codice, 100)
  assert.equal(gv.vivo(mc.persone[0]), false)
  assert.equal(p.capo(mc.casata)!.persona, linea[0])
  // conferma un matrimonio: coniugi e alleanza
  const mm = cs.proposte().find((x) => x.tipo === 'matrimonio')!
  cs.conferma(mm.codice, 100)
  assert.ok(cs.ramo(mm.persone[0])!.coniugi.includes(mm.persone[1]))
  // annullare la stagione annulla nascite, morti e proposte (e ciò che ne è nato); non si rifà
  const stagione = g.leggi({ generi: ['casate-stagione'], limite: 1 })[0]
  g.annulla(stagione.codice, 'prova')
  assert.equal(cs.ramo('N-1')?.casata ?? null, null)
  assert.equal(p.fazioniDi('N-1').length, 0)
  assert.equal(cs.proposte().length, 0)
  assert.equal(gv.vivo(mc.persone[0]), true)
  assert.equal(p.capo(mc.casata)!.persona, mc.persone[0])
  assert.equal(cs.ramo(mm.persone[0])!.coniugi.includes(mm.persone[1]), false)
  assert.equal(cs.stagione(20, mondoVivo), null)
})

test('casate vive spente nel profilo Fermo; senza anagrafe niente nascite', () => {
  const { p, gv, cs } = mondo(11)
  ;(p as unknown as { regole: () => Record<string, unknown> }).regole = () => ({ 'casate.vive.acceso': false })
  assert.equal(cs.stagione(0, { vivo: (x) => gv.vivo(x) }), null)
  ;(p as unknown as { regole: () => Record<string, unknown> }).regole = () => ({ 'casate.vive.nascita': 1 })
  assert.equal(cs.stagione(0, { vivo: (x) => gv.vivo(x) })!.nati, 0)
})
