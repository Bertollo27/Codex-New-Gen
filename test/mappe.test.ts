// Le simulazioni dei cantieri del distretto Mappe che non stanno in simulazioni.test.ts: editor delle BM unificate
// (zone, acque, mura, isole, piantine) e la sua sezione Dungeon. Fuori dal core come le altre prove delle simulazioni.

import { test } from 'node:test'
import assert from 'node:assert/strict'
import { bancoInMemoria, eseguiSimulata, type Banco } from '../client/src/simulazioni/catalogo.ts'
import '../client/src/simulazioni/indice.ts'

const nuovo = (): Banco => bancoInMemoria()
const esegui = (b: Banco, nome: string, dati: unknown) => eseguiSimulata(b, nome, dati)

// ---------- editor di zone delle BM unificate (distretto Mappe, cantiere Zona; Nico 16/12/2026) ----------
import type { ProgettoBM, PiantaBM } from '../condiviso/tipi.ts'

test('il progetto di prova nasce pieno: zone, strade, edifici, natura, il fiume e le mura con torri e porte', async () => {
  const p = await esegui(nuovo(), 'mappe.progetto.leggi', null) as ProgettoBM
  assert.ok(p.zone.length >= 8 && p.edifici.length > 40 && p.natura.length > 200)
  assert.equal(p.acque[0].origine, 'atlante')
  assert.ok(p.strade.find((s) => s.tipo === 'maestra')!.ponti.length >= 1, 'la maestra passa il fiume su un ponte')
  const m = p.muri[0]; assert.ok(m.torri.length > 5 && m.porte.length >= 2 && m.porte.every((q) => q.tipo === 'porta fortificata'))
})

test('una zona dentro un\'altra diventa sotto-zona; Annulla torna indietro', async () => {
  const c = nuovo(), pts = [[120, 130], [160, 130], [160, 170], [120, 170]]
  const t = await esegui(c, 'mappe.zona.tipi', { punti: pts }) as { nomePadre: string; tipi: string[] }
  assert.equal(t.nomePadre, 'Borgo del Guado'); assert.ok(t.tipi.includes('mercato') && !t.tipi.includes('bosco'))
  await assert.rejects(() => esegui(c, 'mappe.zona.crea', { punti: pts, tipo: 'bosco' }), /non ammesso/)
  const p = await esegui(c, 'mappe.zona.crea', { punti: pts, tipo: 'mercato' }) as ProgettoBM
  const z = p.zone.find((q) => q.tipo === 'mercato')!
  assert.ok(z.padre && z.edifici > 5)
  const q = await esegui(c, 'mappe.progetto.annulla', null) as ProgettoBM
  assert.equal(q.zone.some((x) => x.tipo === 'mercato'), false)
})

test('le voci della zona ereditano, si cambiano qui e tornano; un edificio toccato diventa del master e Rigenera non lo tocca', async () => {
  const c = nuovo(), p = await esegui(c, 'mappe.progetto.leggi', null) as ProgettoBM
  const alto = p.zone.find((z) => z.tipo === 'alto')!
  assert.equal(alto.ceto, 'ricco'); assert.equal(alto.fonteCeto, 'tipo')
  let q = await esegui(c, 'mappe.zona.modifica', { id: alto.id, voce: 'dens', valore: 1 }) as ProgettoBM
  assert.equal(q.zone.find((z) => z.id === alto.id)!.voci.find((v) => v.voce === 'dens')!.fonte, 'qui')
  q = await esegui(c, 'mappe.zona.modifica', { id: alto.id, voce: 'dens', valore: null }) as ProgettoBM
  assert.equal(q.zone.find((z) => z.id === alto.id)!.voci.find((v) => v.voce === 'dens')!.fonte, 'tipo')
  const e = q.edifici.find((x) => x.zona === alto.id)!
  q = await esegui(c, 'mappe.edificio.modifica', { id: e.id, piani: 4, sotterranei: 2 }) as ProgettoBM
  assert.equal(q.edifici.find((x) => x.id === e.id)!.origine, 'tuo')
  q = await esegui(c, 'mappe.progetto.rigenera', { zona: alto.id }) as ProgettoBM
  assert.equal(q.edifici.find((x) => x.id === e.id)!.piani, 4)
  const pi = await esegui(c, 'mappe.edificio.pianta', { id: e.id, livello: 'Sotterraneo 2' }) as PiantaBM
  assert.deepEqual(pi.livelli.slice(0, 4), ['Piano 3 (ultimo)', 'Piano 2', 'Piano 1', 'Piano terra'])
  assert.ok(pi.impronta && pi.larghezza > q.edifici.find((x) => x.id === e.id)!.fronte, 'il secondo sotterraneo va oltre l\'impronta')
})

test('acque dipinte e mura disegnate: niente case sull\'acqua né sui muri, porte dove passano le strade', async () => {
  const c = nuovo(), lago = [[130, 200], [180, 196], [184, 236], [132, 240]]
  let p = await esegui(c, 'mappe.acqua.disegna', { tipo: 'lago', punti: lago }) as ProgettoBM
  assert.equal(p.edifici.some((e) => e.x > 135 && e.x < 178 && e.y > 202 && e.y < 234), false)
  p = await esegui(c, 'mappe.muro.disegna', { punti: [[330, 100], [330, 200]], materiale: 'palizzata' }) as ProgettoBM
  const m = p.muri.at(-1)!
  assert.equal(m.materiale, 'palizzata'); assert.ok(m.porte.some((q) => q.strada === 's-maestra'))
  p = await esegui(c, 'mappe.muro.porta', { muro: m.id, punto: [330, 120], tipo: 'postierla' }) as ProgettoBM
  assert.ok(p.muri.at(-1)!.porte.some((q) => q.tipo === 'postierla' && q.origine === 'tuo'))
  await assert.rejects(() => esegui(c, 'mappe.strada.togli', { id: 's-maestra' }), /Atlante/)
})

test("un'isola di quest si posa con i suoi raccordi e si toglie", async () => {
  const c = nuovo()
  let p = await esegui(c, 'mappe.isola.posa', { preset: 'q-locanda', x: 200, y: 250 }) as ProgettoBM
  const is = p.isole.find((i) => i.posata)!
  assert.equal(p.strade.filter((s) => s.isola === is.id).length, 2)
  p = await esegui(c, 'mappe.isola.togli', { id: is.id }) as ProgettoBM
  assert.equal(p.strade.some((s) => s.isola), false)
})

test('la piantina casuale di ottobre: stanze, porte, ingresso e finestre; le stanze si personalizzano e la pianta si rifà', async () => {
  const c = nuovo(), p = await esegui(c, 'mappe.progetto.leggi', null) as ProgettoBM
  const e = p.edifici.find((x) => x.funzione === 'locanda') ?? p.edifici.find((x) => x.fronte * x.profondita > 90)!
  let pi = await esegui(c, 'mappe.edificio.pianta', { id: e.id }) as PiantaBM
  assert.ok(pi.stanze.length >= 2 && pi.muri.length > 0)
  assert.equal(pi.aperture.filter((a) => a.tipo === 'ingresso').length, 1, 'un ingresso dalla strada')
  assert.ok(pi.aperture.some((a) => a.tipo === 'finestra'))
  pi = await esegui(c, 'mappe.stanza.modifica', { id: e.id, livello: 'Piano terra', stanza: 0, tipo: 'Biblioteca', pavimento: 'nobile' }) as PiantaBM
  assert.equal(pi.stanze[0].nome, 'Biblioteca'); assert.equal(pi.stanze[0].pavimento, 'nobile'); assert.equal(pi.stanze[0].tua, true)
  const prima = JSON.stringify(pi.stanze.map((s) => [s.x, s.y, s.w, s.h]))
  pi = await esegui(c, 'mappe.pianta.rifai', { id: e.id, livello: 'Piano terra' }) as PiantaBM
  assert.equal(pi.stanze.some((s) => s.tua), false)
  assert.notEqual(JSON.stringify(pi.stanze.map((s) => [s.x, s.y, s.w, s.h])), prima)
  await esegui(c, 'mappe.edificio.modifica', { id: e.id, condizione: 'diroccato' })
  pi = await esegui(c, 'mappe.edificio.pianta', { id: e.id }) as PiantaBM
  assert.equal(pi.condizione, 'diroccato')
})


// ---------- editor dei dungeon (cantiere Dungeon) ----------
import type { DungeonBM } from '../condiviso/dungeon.ts'

test('il dungeon di prova nasce pieno: cripta con caverna sotto, scala allineata, richieste della quest al loro posto', async () => {
  const c = nuovo(), d = await esegui(c, 'mappe.dungeon.leggi', null) as DungeonBM
  assert.equal(d.livelli.length, 2)
  assert.ok(d.stanze.length >= 4 && d.passaggi.length >= d.stanze.length - 1)
  assert.ok(d.stanze.some((s) => s.radice))
  const giu = d.stanze.find((s) => s.scala === 'giu')!
  const sotto = await esegui(c, 'mappe.dungeon.leggi', { livello: 1 }) as DungeonBM
  const su = sotto.stanze.find((s) => s.scala === 'su')!
  assert.deepEqual([su.x, su.y], [giu.x, giu.y])
  for (const r of sotto.quest.richieste.filter((x) => x.obbligata)) assert.ok(r.ok && r.inFondo, r.nome)
  assert.ok(sotto.stanze.every((s) => s.profondita >= 0), 'ogni stanza si raggiunge')
})

test('ogni tipo di dungeon genera stanze collegate senza sovrapporle', async () => {
  for (const tipo of ['caverna', 'tana', 'cripta', 'tempio', 'sotterraneo', 'rovine', 'fogna', 'miniera', 'labirinto']) {
    const c = nuovo(), d = await esegui(c, 'mappe.dungeon.imposta', { tipo }) as DungeonBM
    assert.equal(d.tipo, tipo)
    assert.ok(d.stanze.length >= 3, tipo)
    assert.ok(d.stanze.every((s) => s.profondita >= 0), `${tipo}: ogni stanza si raggiunge`)
    for (const a of d.stanze) for (const b of d.stanze) if (a.id < b.id) assert.ok(!(a.x < b.x + b.w && b.x < a.x + a.w && a.y < b.y + b.h && b.y < a.y + a.h), `${tipo}: ${a.num} e ${b.num} si sovrappongono`)
  }
})

test('la stanza tua resta quando rigeneri; ↺ la ridà al Codex; Annulla torna indietro', async () => {
  const c = nuovo()
  let d = await esegui(c, 'mappe.dungeon.stanza.crea', { x: 2, y: 2, w: 5, h: 4 }) as DungeonBM
  const mia = d.stanze.find((s) => s.tua)!
  assert.ok(d.passaggi.some((g) => g.a === mia.id || g.b === mia.id), 'collegata alla più vicina')
  d = await esegui(c, 'mappe.dungeon.stanza.modifica', { id: mia.id, nome: 'La tana del ladro', fun: 'tesoro' }) as DungeonBM
  d = await esegui(c, 'mappe.dungeon.rigenera', { altro: true }) as DungeonBM
  const ancora = d.stanze.find((s) => s.id === mia.id)!
  assert.equal(ancora.nome, 'La tana del ladro'); assert.equal(ancora.fun, 'tesoro')
  d = await esegui(c, 'mappe.dungeon.stanza.torna', { id: mia.id }) as DungeonBM
  assert.ok(!d.stanze.some((s) => s.tua && s.id === mia.id))
  const prima = d.annullabili
  d = await esegui(c, 'mappe.dungeon.annulla', null) as DungeonBM
  assert.equal(d.annullabili, prima - 1)
  assert.equal(d.stanze.find((s) => s.id === mia.id)?.nome, 'La tana del ladro')
  await assert.rejects(esegui(c, 'mappe.dungeon.stanza.crea', { x: 2, y: 2, w: 2, h: 2 }), /3 × 3/)
})

test('passaggi: collega, cambia porta e trappola, togli; voci a matrioska e livelli', async () => {
  const c = nuovo()
  let d = await esegui(c, 'mappe.dungeon.leggi', null) as DungeonBM
  const [a, b] = d.stanze.slice(-2)
  if (!d.passaggi.some((g) => (g.a === a.id && g.b === b.id) || (g.a === b.id && g.b === a.id))) d = await esegui(c, 'mappe.dungeon.passaggio.crea', { a: a.id, b: b.id }) as DungeonBM
  d = await esegui(c, 'mappe.dungeon.passaggio.modifica', { a: a.id, b: b.id, porta: 'cancello', trappola: 'dardi' }) as DungeonBM
  const g = d.passaggi.find((x) => (x.a === a.id && x.b === b.id) || (x.a === b.id && x.b === a.id))!
  assert.equal(g.porta, 'cancello'); assert.equal(g.trappola, 'dardi'); assert.ok(g.tuo && g.trappolaIn)
  d = await esegui(c, 'mappe.dungeon.passaggio.togli', { a: a.id, b: b.id }) as DungeonBM
  assert.ok(!d.passaggi.some((x) => (x.a === a.id && x.b === b.id) || (x.a === b.id && x.b === a.id)))
  d = await esegui(c, 'mappe.dungeon.imposta', { voce: 'stanze', valore: 12 }) as DungeonBM
  assert.equal(d.voci.find((v) => v.k === 'stanze')?.qui, true)
  d = await esegui(c, 'mappe.dungeon.imposta', { voce: 'stanze', valore: null }) as DungeonBM
  assert.equal(d.voci.find((v) => v.k === 'stanze')?.qui, false)
  d = await esegui(c, 'mappe.dungeon.livello.aggiungi', null) as DungeonBM
  assert.equal(d.livelli.length, 3); assert.equal(d.livello, 2)
  d = await esegui(c, 'mappe.dungeon.livello.imposta', { nome: 'Le cisterne', tipo: 'fogna' }) as DungeonBM
  assert.equal(d.livelli[2].nome, 'Le cisterne'); assert.equal(d.livelli[2].tipo, 'fogna')
  d = await esegui(c, 'mappe.dungeon.livello.togli', null) as DungeonBM
  assert.equal(d.livelli.length, 2)
  const radice = d.stanze.find((s) => s.radice)!
  await assert.rejects(esegui(c, 'mappe.dungeon.stanza.togli', { id: radice.id }), /ingresso/)
  d = await esegui(c, 'mappe.dungeon.imposta', { quest: false }) as DungeonBM
  assert.equal(d.quest.attiva, false)
})
