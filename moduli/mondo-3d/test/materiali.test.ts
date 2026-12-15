// Prove della libreria dei materiali (filiera nuova, Nico 15/12/2026): la scheda delle assi è catalogata senza errori,
// le esclusioni tengono, il campo d'uso è l'incrocio dei valori, la copertura trova i buchi, la scelta è fissa per
// gruppo e alterna A/B/C, la revisione cambia la regola, il vocabolario è quello della situazione di NG.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { chmodSync, mkdirSync, mkdtempSync, readFileSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join, resolve } from 'node:path'
import { esegui } from '../server/azioni.ts'
import { lavoro } from '../server/cottura.ts'
import { creaConForme } from '../server/progetti.ts'
import { dimenticaVocabolario } from '../server/vocabolario.ts'
import type { Combinazione, Copertura, Libreria, Scelta, Vocabolario } from '../condiviso.ts'

const nuovo = () => ({ dati: mkdtempSync(join(tmpdir(), 'mondo3d-mat-')) })
const az = <T>(ctx: { dati: string }, nome: string, dati?: unknown) => esegui(ctx, nome, dati) as T
const ASSI = 'ms-0001'

test('ogni scheda della libreria passa la prova: niente errori, niente Da fare, codici dei valori unici in tutta la libreria', () => {
  const ctx = nuovo()
  const elenco = az<{ codice: string }[]>(ctx, 'mondo3d.materiali.elenco')
  assert.deepEqual(elenco.map((m) => m.codice).sort(), ['ms-0001', 'ms-0002', 'ms-0003', 'ms-0004', 'ms-0005', 'ms-0006', 'ms-0007', 'ms-0008', 'ms-0009', 'ms-0010', 'ms-0011', 'ms-0012', 'ms-0013', 'ms-0014', 'ms-0015', 'ms-0016'])
  const codici: string[] = []
  for (const m of elenco) {
    const l = az<Libreria>(ctx, 'mondo3d.materiale.leggi', { materiale: m.codice })
    assert.deepEqual(l.prova.errori, [], m.codice)
    assert.deepEqual(l.prova.dafare, [], m.codice)
    assert.equal(l.combinazioni.tutte, l.scheda.assi.reduce((n, a) => n * a.valori.length, 1))
    assert.equal(l.combinazioni.tutte, l.combinazioni.escluse.length + l.combinazioni.senza_uso + l.combinazioni.valide)
    codici.push(...l.scheda.assi.flatMap((a) => a.valori.map((v) => v.codice)))
  }
  assert.equal(new Set(codici).size, codici.length)
})

test("nessuna combinazione valida cade in un'esclusione, e ognuna ha almeno un uso in ogni campo", () => {
  const ctx = nuovo()
  const c = az<Combinazione[]>(ctx, 'mondo3d.materiale.combinazioni', { materiale: ASSI })
  assert.ok(!c.some((x) => x.valori.rilievo === 'bruciato' && x.valori.vernice !== 'nessuna'))
  assert.ok(!c.some((x) => x.valori.lusso === 'lussuoso' && ['rotto', 'bruciato'].includes(x.valori.rilievo)))
  assert.ok(c.every((x) => Object.values(x.campo).every((l) => l.length > 0)))
  assert.equal(new Set(c.map((x) => x.codice)).size, c.length)
  const lucido = c.find((x) => x.valori.lusso === 'lussuoso')!
  assert.deepEqual(lucido.campo.ceto, ['ricco'])
  assert.deepEqual(lucido.campo.ambiente, ['interno'])
})

test('la copertura per uso mostra i buchi: la villa ricca bruciata non ha assi', () => {
  const k = az<Copertura>(nuovo(), 'mondo3d.materiale.copertura', { materiale: ASSI })
  const n = (r: string, c: string) => k.conta[k.valori_righe.indexOf(r)][k.valori_colonne.indexOf(c)]
  assert.equal(n('ricco', 'bruciato'), 0)
  assert.ok(n('povero', 'integro') > 0)
  assert.equal(k.buchi, k.conta.flat().filter((x) => !x).length)
})

test('la scelta è fissa per gruppo, alterna la versione per forma e rispetta il luogo', () => {
  const ctx = nuovo()
  const luogo = { tipo: 'pavimento', materiale: 'legno scuro', ceto: 'povero', condizione: 'abbandonato', tinta: 'rosso' }
  const a = az<Scelta>(ctx, 'mondo3d.materiale.scegli', { materiale: ASSI, luogo, gruppo: 'p3-0001 sala', forma: 'fo-0001' })
  const versioni = new Set<string>()
  for (let i = 1; i <= 12; i++) {
    const b = az<Scelta>(ctx, 'mondo3d.materiale.scegli', { materiale: ASSI, luogo, gruppo: 'p3-0001 sala', forma: `fo-${String(i).padStart(4, '0')}` })
    assert.equal(b.combinazione.codice, a.combinazione.codice)
    versioni.add(b.versione)
  }
  assert.equal(versioni.size, 3)
  assert.equal(a.combinazione.valori.vernice, 'rossa')
  assert.ok(['consumato', 'rotto'].includes(a.combinazione.valori.rilievo))
  assert.ok(['scura', 'rossiccia', 'grigia'].includes(a.combinazione.valori.tinta))
  assert.equal(az(ctx, 'mondo3d.materiale.scegli', { materiale: ASSI, luogo: { ...luogo, ceto: 'ricco', condizione: 'bruciato', tinta: 'nessuna' } }), null)
})

test('la revisione cambia la regola: rilievo suo diventa Da fare, fuori toglie il valore, da rivedere torna com era', () => {
  const ctx = nuovo()
  const l = az<Libreria>(ctx, 'mondo3d.materiale.leggi', { materiale: ASSI })
  const povero = l.scheda.assi.find((a) => a.nome === 'lusso')!.valori.find((x) => x.nome === 'povero')!
  let r = az<Libreria>(ctx, 'mondo3d.materiale.decidi', { materiale: ASSI, valore: povero.codice, esito: 'rilievo suo', nota: 'fibre sollevate' })
  assert.ok(r.prova.dafare.some((x) => x.includes('povero')))
  assert.ok(r.scheda.assi.find((a) => a.nome === 'lusso')!.valori.find((x) => x.nome === 'povero')!.cambia.includes('rilievo suo'))
  r = az<Libreria>(ctx, 'mondo3d.materiale.decidi', { materiale: ASSI, valore: povero.codice, esito: 'fuori' })
  assert.ok(!r.scheda.assi.find((a) => a.nome === 'lusso')!.valori.some((x) => x.nome === 'povero'))
  assert.ok(r.combinazioni.valide < l.combinazioni.valide)
  r = az<Libreria>(ctx, 'mondo3d.materiale.decidi', { materiale: ASSI, valore: povero.codice, esito: 'da rivedere' })
  assert.equal(r.combinazioni.valide, l.combinazioni.valide)
  assert.throws(() => az(ctx, 'mondo3d.materiale.decidi', { materiale: ASSI, valore: povero.codice, esito: 'boh' }))
})

test('i campioni (livello 2): un campione per valore, e gli avvisi quando la scheda non dice cosa cambia', async () => {
  const ctx = nuovo()
  const l = az<Libreria>(ctx, 'mondo3d.materiale.leggi', { materiale: ASSI })
  // Blender finto: scrive un'analisi dove «povero» cambia molto il rilievo e «miele»… non c'è (è la base)
  const f = join(mkdtempSync(join(tmpdir(), 'blender-')), 'blender')
  writeFileSync(f, `#!/bin/sh\nd=$(dirname "$6")\necho '{"campioni":[{"asse":"","valore":"base","combinazione":"x","file":"base.png"},{"asse":"lusso","valore":"povero","combinazione":"y","file":"lusso-povero.png","rilievo":2,"colore":0.01}]}' > "$d/analisi.json"\n`)
  chmodSync(f, 0o755)
  az(ctx, 'mondo3d.cottura.blender', { percorso: f })
  assert.equal(az<Libreria>(ctx, 'mondo3d.materiale.campioni', { materiale: ASSI }).campioni.stato, 'in corso')
  let c = l
  for (let i = 0; i < 100 && (c = az<Libreria>(ctx, 'mondo3d.materiale.leggi', { materiale: ASSI })).campioni.stato === 'in corso'; i++) await new Promise((r) => setTimeout(r, 20))
  assert.equal(c.campioni.stato, 'fatti')
  assert.ok(c.prova.avvisi.some((x) => x.includes('povero') && x.includes('rilievo suo')))
  const lavoroFatto = JSON.parse(readFileSync(join(ctx.dati, 'mondo-3d', 'materiali', ASSI, 'ultimi', 'lavoro.json'), 'utf8'))
  assert.equal(lavoroFatto.campioni.length, 1 + l.scheda.assi.reduce((n, a) => n + a.valori.length - 1, 0))
})

test('la cottura sceglie la scheda da tipo e materiale: assi sul legno, pietra sulla soglia, paglia sul tetto, niente sulla stoffa', () => {
  const ctx = nuovo()
  const voc = az<Vocabolario>(ctx, 'mondo3d.vocabolario.leggi').valori
  const per = (p: Record<string, string>) => Object.fromEntries(Object.entries(p).map(([k, n]) => [k, voc.find((x) => x.proprieta === k && x.nome === n)!.codice]))
  const p = creaConForme(ctx, { nome: 'Capanno', livello: 'luogo' }, [
    { primitiva: 'blocco', nome: 'Pavimento', pos: [0, 0, 0], dim: [4, 4, 0.1], proprieta: per({ tipo: 'pavimento', materiale: 'legno chiaro', ceto: 'povero' }) },
    { primitiva: 'blocco', nome: 'Pontile', pos: [8, 0, 0], dim: [6, 2, 0.1], proprieta: per({ tipo: 'pavimento', materiale: 'legno scuro' }) },
    { primitiva: 'blocco', nome: 'Soglia', pos: [0, -2.2, 0], dim: [1, 0.4, 0.1], proprieta: per({ tipo: 'pavimento', materiale: 'pietra' }) },
    { primitiva: 'blocco', nome: 'Tetto', pos: [0, 0, 3], dim: [4.4, 4.4, 0.2], proprieta: per({ tipo: 'tetto', materiale: 'paglia' }) },
    { primitiva: 'piano', nome: 'Tappeto', pos: [0, 0, 0.06], dim: [2, 1, 0.01], proprieta: per({ tipo: 'pavimento', materiale: 'stoffa' }) },
  ])
  const [pav, pontile, soglia, tetto, tappeto] = lavoro(ctx, p.codice, '/x').forme
  assert.equal(pav.materiale?.ricetta, 'assi')
  assert.equal(pav.materiale?.valori.lusso, 'povero')
  assert.notEqual(pontile.materiale?.valori.lusso, 'lussuoso', 'fuori dal tetto: esterno, niente cera')
  assert.equal(soglia.materiale?.ricetta, 'pietra')
  assert.equal(soglia.materiale?.valori.posa, 'lastre')
  assert.equal(tetto.materiale?.ricetta, 'paglia')
  assert.equal(tetto.materiale?.valori.forma, 'tetto di paglia')
  assert.equal(tappeto.materiale, undefined)
})

test('sugli oggetti il disegno segue il pezzo: legno lavorato su tavolo e botte, corteccia sull\'albero, il pavimento resta del mondo', () => {
  const ctx = nuovo()
  const voc = az<Vocabolario>(ctx, 'mondo3d.vocabolario.leggi').valori
  const per = (p: Record<string, string>) => Object.fromEntries(Object.entries(p).map(([k, n]) => [k, voc.find((x) => x.proprieta === k && x.nome === n)!.codice]))
  const p = creaConForme(ctx, { nome: 'Cortile', livello: 'luogo' }, [
    { primitiva: 'blocco', nome: 'Pavimento', pos: [0, 0, 0], dim: [6, 6, 0.1], proprieta: per({ tipo: 'pavimento', materiale: 'legno chiaro' }) },
    { primitiva: 'blocco', nome: 'Tavolo', pos: [0, 0, 0.4], dim: [2, 0.8, 0.8], proprieta: per({ tipo: 'tavolo', materiale: 'legno chiaro' }) },
    { primitiva: 'cilindro', nome: 'Botte', pos: [2, 0, 0.5], dim: [0.7, 0.7, 1], proprieta: per({ tipo: 'botte', materiale: 'legno scuro' }) },
    { primitiva: 'cilindro', nome: 'Albero', pos: [5, 5, 1.5], dim: [0.5, 0.5, 3], proprieta: per({ tipo: 'albero', materiale: 'legno scuro' }) },
  ])
  const [pav, tavolo, botte, albero] = lavoro(ctx, p.codice, '/x').forme
  assert.equal(pav.materiale?.oggetto, false)
  assert.equal(tavolo.materiale?.ricetta, 'legno')
  assert.equal(tavolo.materiale?.valori.taglio, 'massello')
  assert.equal(tavolo.materiale?.oggetto, true)
  assert.equal(botte.materiale?.valori.taglio, 'doghe')
  assert.equal(albero.materiale?.ricetta, 'tronchi')
  assert.equal(albero.materiale?.valori.forma, 'tronco con corteccia')
})

test('vocabolario unico: ordine e condizione hanno le parole della situazione di NG; la vecchia «stato» passa lì', () => {
  const sql = readFileSync(resolve(import.meta.dirname, '../../../server/db/migrazioni/004-situazione.sql'), 'utf8')
  const parole = (asse: string) => JSON.parse(new RegExp(`\\('${asse}', '(\\[[^\\]]*\\])'`).exec(sql)![1]) as string[]
  const ctx = nuovo()
  const v = az<Vocabolario>(ctx, 'mondo3d.vocabolario.leggi')
  for (const asse of ['ordine', 'condizione']) assert.deepEqual(v.valori.filter((x) => x.proprieta === asse).map((x) => x.nome).sort(), parole(asse).sort())
  // un vocabolario di prima, con «stato»: i codici restano, cambia la proprietà
  const vecchio = nuovo()
  mkdirSync(join(vecchio.dati, 'mondo-3d'), { recursive: true })
  const num = (c: string) => Number(c.slice(3))
  const ultimo = num(v.valori.find((x) => x.nome === 'vento')!.codice)       // l'ultimo valore della base di prima
  const vecchi: Record<string, string> = { curato: 'ordinato', 'in disordine': 'in disordine', 'in rovina': 'rotto', abbandonato: 'abbandonato' }
  const prima = { prossimo: ultimo + 2, valori: v.valori.filter((x) => num(x.codice) <= ultimo)
    .map((x) => x.nome in vecchi && ['ordine', 'condizione'].includes(x.proprieta) ? { ...x, proprieta: 'stato', nome: vecchi[x.nome] } : x)
    .concat({ codice: `pv-00${ultimo + 1}`, proprieta: 'tipo', nome: 'altare' }) }
  const rotto = prima.valori.find((x) => x.nome === 'rotto')!.codice
  writeFileSync(join(vecchio.dati, 'mondo-3d', 'vocabolario.json'), JSON.stringify(prima))
  dimenticaVocabolario()
  const dopo = az<Vocabolario>(vecchio, 'mondo3d.vocabolario.leggi')
  assert.deepEqual(dopo.valori.find((x) => x.codice === rotto), { codice: rotto, proprieta: 'condizione', nome: 'in rovina' })
  assert.equal(dopo.valori.find((x) => x.nome === 'altare')!.codice, `pv-00${ultimo + 1}`, 'il valore del master tiene il suo codice')
  assert.ok(!dopo.valori.some((x) => x.proprieta === 'stato'))
  assert.equal(new Set(dopo.valori.map((x) => x.codice)).size, dopo.valori.length)
})

test('ogni ricetta sa fare i rilievi che la sua scheda dice (sa_fare = strati della ricetta)', () => {
  const ctx = nuovo()
  for (const m of az<{ codice: string; ricetta: string }[]>(ctx, 'mondo3d.materiali.elenco')) {
    const py = readFileSync(resolve(import.meta.dirname, `../blender/materiali/${m.ricetta}.py`), 'utf8')
    const chiavi = [...(/STRATI_RILIEVO = \{([^}]*)\}/s.exec(py)![1]).matchAll(/'([a-z ]+)':/g)].map((x) => x[1])
    const l = az<Libreria>(ctx, 'mondo3d.materiale.leggi', { materiale: m.codice })
    assert.deepEqual(l.scheda.sa_fare.rilievo, chiavi, m.codice)
    assert.deepEqual(l.scheda.assi.find((a) => a.nome === 'rilievo')!.valori.map((x) => x.nome), chiavi, m.codice)
  }
})
