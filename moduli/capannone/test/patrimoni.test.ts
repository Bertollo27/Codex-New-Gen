// LE PROVE DEI BENI E DEGLI ESERCITI (capannone, motore politico, tappa 6): i beni rendono oro, il mantenimento dei
// soldati cresce in modo esponenziale e fa da tetto naturale, in rosso i soldati disertano, l'Annulla della settimana
// toglie tutto, le mosse leggono ricchezza e forza da oro e soldati, il mercato dà la resa dei beni produttivi, Fermo spegne.

import { test } from 'node:test'
import assert from 'node:assert/strict'
import { Giornale } from '../motori/giornale/giornale.ts'
import { Politica } from '../motori/politica/politica.ts'
import { Governi } from '../motori/politica/governi.ts'
import { Influenza } from '../motori/politica/influenza.ts'
import { Mosse } from '../motori/politica/mosse.ts'
import { Patrimoni, type CatalogoBeni } from '../motori/politica/patrimoni.ts'
import BENI from '../motori/politica/beni.json' with { type: 'json' }
import MOSSE from '../motori/politica/mosse.json' with { type: 'json' }

const SETTIMANA = 7 * 1440
const AREE = ['A-CITTA', 'A-PORTO']
function mondo(o: { seme?: number; regole?: Record<string, unknown>; prezzo?: (a: string, m: string) => number | null; attitudini?: Record<string, string[]> } = {}) {
  const g = new Giornale(':memory:')
  const regole: Record<string, unknown> = { 'patrimoni.rotazione': false, ...(o.regole ?? {}) }
  const p = new Politica(g, { regole: () => regole })
  const gv = new Governi(p, {})
  const inf = new Influenza(p, { padre: (a) => (a === 'A-PORTO' ? 'A-CITTA' : null) })
  for (const [fz, nome, capo] of [['FZ-RE', 'Corona', 'P-re'], ['FZ-GILDA', 'Gilda', 'P-gilda'], ['FZ-LAME', 'Lame', 'P-lama']]) {
    p.fonda({ codice: fz, nome, tipo: 'prova' }, 0)
    p.entra(capo, fz, 'capo', 0)
  }
  inf.semina('A-CITTA', [{ fazione: 'FZ-RE', governa: true }, { fazione: 'FZ-GILDA' }, { fazione: 'FZ-LAME' }], 0, 5)
  const att = o.attitudini ?? { 'FZ-RE': ['prudente'], 'FZ-GILDA': ['mercantile'], 'FZ-LAME': ['marziale'] }
  const pa = new Patrimoni(p, { influenza: inf, governi: gv, seme: o.seme ?? 3, aree: () => AREE, abitanti: (a) => (a === 'A-CITTA' ? 2000 : 0),
    attitudini: (f) => att[f] ?? [], prezzo: o.prezzo ? (a, m) => o.prezzo!(a, m) : undefined })
  return { g, p, gv, inf, pa, regole }
}

test('catalogo: beni produttivi e commerciali, attitudini note, resa che ripaga il costo in mesi', () => {
  const c = BENI as CatalogoBeni
  const note = new Set(MOSSE.attitudini.map((a) => a.id))
  assert.ok(c.beni.some((b) => b.genere === 'produttivo') && c.beni.some((b) => b.genere === 'commerciale'))
  for (const b of c.beni) {
    for (const a of b.attitudini) assert.ok(note.has(a), `${b.id}: ${a}`)
    assert.ok(b.resa > b.spesa, b.id)
    const settimane = b.costo / (b.resa - b.spesa)
    assert.ok(settimane > 8 && settimane < 30, `${b.id}: ripaga in ${settimane} settimane`)
    if (b.genere === 'produttivo') assert.ok(b.merce && b.pezzi, b.id)
  }
})

test('mantenimento esponenziale: oltre una parte degli abitanti i soldati non si pagano (tetto naturale)', () => {
  const { pa } = mondo()
  const ab = pa.abitantiDi('FZ-RE')
  assert.ok(ab > 1000)
  const uno = pa.mantenimento('FZ-RE', 1)
  const dieci = pa.mantenimento('FZ-RE', Math.round(ab * 0.1))
  const venti = pa.mantenimento('FZ-RE', Math.round(ab * 0.2))
  assert.ok(uno >= 1)
  // al 10% ogni soldato costa e^2 (7,4 volte), al 20% e^4 (54 volte)
  assert.ok(dieci / Math.round(ab * 0.1) > 7 && dieci / Math.round(ab * 0.1) < 8)
  assert.ok(venti / Math.round(ab * 0.2) > 50)
  // il tetto: quanti soldati pagano le entrate nette, molto meno degli abitanti
  pa.acquista('FZ-RE', 'miniera', 'A-CITTA', 0, { gratis: true })
  const t = pa.tetto('FZ-RE', 0)
  assert.ok(t > 0 && t < ab * 0.1, `tetto ${t}`)
  assert.ok(pa.mantenimento('FZ-RE', t) <= 34 - 10 && pa.mantenimento('FZ-RE', t + 1) > 24)
})

test('semina e settimana: i beni rendono, il bilancio è segreto, i marziali arruolano senza superare il tetto, chi va in rosso perde soldati', () => {
  const { g, pa } = mondo()
  assert.ok(pa.semina(0, 'banco') >= 3)
  for (const fz of ['FZ-RE', 'FZ-GILDA', 'FZ-LAME']) assert.ok(pa.beni(fz).length >= 1)
  const oro0 = pa.oro('FZ-GILDA')
  const e = pa.settimana(SETTIMANA)!
  assert.equal(e.bilanci, 3)
  assert.equal(pa.settimana(SETTIMANA + 60), null)
  const b = pa.bilancio('FZ-GILDA')!
  assert.equal(b.netto, b.entrate - b.spese - b.mantenimento)
  assert.ok(g.leggi({ generi: ['bilancio'] }).every((f) => f.segreto))
  // la gilda ha comprato o messo da parte, mai perso oro senza motivo
  assert.ok(pa.oro('FZ-GILDA') >= oro0 + b.netto - 1000)
  // venti settimane: i marziali crescono ma restano sotto il tetto con il mantenimento coperto
  for (let w = 2; w < 22; w++) pa.settimana(w * SETTIMANA)
  const s = pa.soldati('FZ-LAME')
  assert.ok(s > 0)
  assert.ok(s < pa.abitantiDi('FZ-LAME') * 0.15, `soldati ${s} su ${pa.abitantiDi('FZ-LAME')}`)
  // in rosso: un debito grosso fa disertare
  pa.versa('FZ-LAME', -100_000, 22 * SETTIMANA, 'prova')
  const prima = pa.soldati('FZ-LAME')
  const r = pa.settimana(23 * SETTIMANA)!
  assert.ok(r.disertori > 0)
  assert.ok(pa.soldati('FZ-LAME') < prima)
})

test('Annulla: la settimana annullata toglie bilanci, arruolamenti e compere; un bene annullato toglie anche il suo prezzo', () => {
  const { g, pa } = mondo()
  pa.semina(0)
  const prima = ['FZ-RE', 'FZ-GILDA', 'FZ-LAME'].map((f) => [pa.oro(f), pa.soldati(f), pa.beni(f).length])
  pa.settimana(SETTIMANA)
  const k = g.leggi({ generi: ['bilancio-settimana'], limite: 1 })[0]
  g.annulla(k.codice, 'prova')
  assert.deepEqual(['FZ-RE', 'FZ-GILDA', 'FZ-LAME'].map((f) => [pa.oro(f), pa.soldati(f), pa.beni(f).length]), prima)
  assert.equal(pa.settimana(SETTIMANA + 100), null)
  const oro = pa.oro('FZ-RE')
  const b = pa.acquista('FZ-RE', 'fondaco', 'A-CITTA', 10)
  assert.equal(pa.oro('FZ-RE'), oro - 260)
  g.annulla(b.codice, 'prova')
  assert.equal(pa.oro('FZ-RE'), oro)
  assert.ok(!pa.beni('FZ-RE').some((x) => x.tipo === 'fondaco'))
  // cedere un bene: metà del costo, e il bene non rende più
  const c = pa.acquista('FZ-RE', 'mulino', 'A-CITTA', 20, { gratis: true })
  const o2 = pa.oro('FZ-RE')
  pa.cedi(c.codice, 30)
  assert.equal(pa.oro('FZ-RE'), o2 + 100)
  assert.ok(!pa.beni('FZ-RE').some((x) => x.codice === c.codice))
})

test('il mercato dà la resa dei produttivi (pezzi × prezzo × margine); i diritti di pedaggio solo dove si comanda', () => {
  const { pa } = mondo({ prezzo: (_a, m) => (m === 'grano' ? 2 : null) })
  pa.acquista('FZ-GILDA', 'campi', 'A-CITTA', 0, { gratis: true })
  pa.acquista('FZ-GILDA', 'vigna', 'A-CITTA', 0, { gratis: true })
  const e = pa.entrate('FZ-GILDA', 0)
  // campi: 40 × 2 × 0,3 = 24; vigna senza prezzo: resa fissa 13
  assert.equal(e.entrate, 24 + 13)
  assert.equal(e.spese, 2 + 3)
  // la Gilda non comanda nessuna area: la semina non le dà pedaggi né diritti di mercato
  for (let seme = 0; seme < 15; seme++) {
    const { pa: pb } = mondo({ seme, attitudini: { 'FZ-GILDA': ['ambiziosa', 'spietata'] } })
    pb.semina(0)
    assert.ok(!pb.beni('FZ-GILDA').some((b) => b.tipo === 'pedaggio' || b.tipo === 'mercato'), `seme ${seme}`)
  }
})

test('le mosse leggono ricchezza e forza dai patrimoni, e le loro risorse diventano oro e soldati; Fermo spegne', () => {
  const { g, p, gv, inf, pa, regole } = mondo()
  const mo = new Mosse(p, { influenza: inf, governi: gv, seme: 3, aree: () => AREE, risorse: (f, r) => pa.valore(f, r) })
  pa.versa('FZ-RE', 400 - pa.oro('FZ-RE'), 0, 'prova')
  // 400 d'oro con scala 400: 1 − e^−1 = 63
  assert.equal(mo.risorsa('FZ-RE', 'ricchezza'), 63)
  const oro = pa.oro('FZ-RE')
  g.scrivi({ genere: 'risorsa', chi: ['FZ-RE'], quando: 1, origine: 'motore', da: 'politica-mosse', dati: { ricchezza: -3 } })
  assert.equal(pa.oro('FZ-RE'), oro - 30)
  mo.fissa('FZ-RE', 'forza', 50, 2)
  assert.equal(mo.risorsa('FZ-RE', 'forza'), 50)
  regole['patrimoni.acceso'] = false
  assert.equal(pa.settimana(SETTIMANA), null)
  mo.chiudi()
})

test('a rotazione (di base): ogni fazione fa il bilancio nel suo giorno della settimana', () => {
  const { pa, g } = mondo({ regole: { 'patrimoni.rotazione': true } })
  pa.semina(0)
  let n = 0
  for (let gg = 7; gg < 14; gg++) { const e = pa.settimana(gg * 1440 + 30); n += e?.bilanci ?? 0 }
  assert.equal(n, 3)
  assert.equal(g.leggi({ generi: ['bilancio'] }).length, 3)
  assert.equal(new Set(g.leggi({ generi: ['bilancio'] }).map((f) => f.quando)).size > 1, true)
})
