// Prove delle sagome degli oggetti: catalogo, schede in regola, combinazioni, scelta per luogo e forma, lavoro di cottura.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { mkdtempSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { catalogo, combinazioni, controlla, sagome, sagomaPer, type Luogo } from '../server/sagome.ts'
import { esegui } from '../server/azioni.ts'
import { lavoro } from '../server/cottura.ts'
import type { ProgettoVista, Vocabolario } from '../condiviso.ts'

const comune: Luogo = { ceto: 'comune', ordine: 'vissuto', condizione: 'integro' }

test('il catalogo: 128 voci con codice fisso og- e misure in metri', () => {
  const c = catalogo()
  assert.equal(c.length, 128)
  assert.equal(new Set(c.map((v) => v.codice)).size, 128)
  assert.ok(c.every((v, i) => v.codice === `og-${String(i + 1).padStart(4, '0')}` && v.misura.length === 3 && v.misura.every((x) => x > 0)))
  assert.deepEqual(c.filter((v) => v.verificata).map((v) => v.nome), ['tavolo', 'sedia', 'sgabello', 'panca', 'letto', 'botte', 'cassa'])
})

test('le schede delle sagome sono in regola e ognuna ha combinazioni', () => {
  const s = sagome()
  assert.deepEqual(s.map((x) => x.tipo), ['tavolo', 'sedia', 'sgabello', 'panca', 'botte', 'cassa', 'letto'])
  for (const x of s) assert.ok(combinazioni(x).length > 1, x.nome)
  const rotta = structuredClone(s[0])
  rotta.codice = 'sg-0099'   // una scheda nuova che ricopia i codici del tavolo
  rotta.assi[0].valori[1].cambia = ['colore']
  rotta.esclusioni.push({ se: { gambe: 'a razzo' }, non: {} })
  const e = controlla(rotta, s)
  assert.ok(e.some((x) => /colore/.test(x)) && e.some((x) => /a razzo/.test(x)) && e.some((x) => /già usato/.test(x)))
})

test('le esclusioni tolgono le accoppiate senza senso', () => {
  const t = sagome().find((x) => x.tipo === 'tavolo')!
  assert.ok(!combinazioni(t).some((c) => c.gambe === 'a cavalletto' && c.piano === 'rotondo'))
})

test('la variante dipende dal luogo e resta fissa per la forma', () => {
  const a = sagomaPer('sedia', { ...comune, ceto: 'povero' }, 'p3-0001 fo-0001')!
  assert.deepEqual(a, sagomaPer('sedia', { ...comune, ceto: 'povero' }, 'p3-0001 fo-0001'))
  for (let i = 0; i < 30; i++) {
    const v = sagomaPer('sedia', { ...comune, ceto: 'povero' }, `fo-${i}`)!.valori
    assert.notEqual(v.schienale, 'imbottito'); assert.notEqual(v.braccioli, 'con braccioli')
    assert.equal(sagomaPer('tavolo', { ...comune, ordine: 'devastato' }, `fo-${i}`)!.valori.stato, 'rovesciato')
    assert.notEqual(sagomaPer('tavolo', { ...comune, ordine: 'in disordine' }, `fo-${i}`)!.valori.stato, 'rovesciato', 'in disordine non si rovescia')
    assert.equal(sagomaPer('tavolo', comune, `fo-${i}`, true)!.valori.piano, 'rotondo', 'la forma tonda prende il piano rotondo')
    assert.notEqual(sagomaPer('tavolo', comune, `fo-${i}`)!.valori.piano, 'rotondo')
  }
  assert.equal(sagomaPer('armadio', comune, 'fo-1'), null)
})

test('il lavoro di cottura porta la sagoma con i materiali dei suoi pezzi', () => {
  const ctx = { dati: mkdtempSync(join(tmpdir(), 'sagome-')) }
  const az = <T>(n: string, d?: unknown) => esegui(ctx, n, d) as T
  const v = az<Vocabolario>('mondo3d.vocabolario.leggi').valori
  const c = (k: string, n: string) => v.find((x) => x.proprieta === k && x.nome === n)!.codice
  const p = az<ProgettoVista>('mondo3d.progetto.crea', { nome: 'Sala' })
  const { forma } = az<{ forma: string }>('mondo3d.forma.aggiungi', { progetto: p.codice, primitiva: 'blocco', dim: [0.5, 0.5, 1] })
  az('mondo3d.forma.proprieta', { progetto: p.codice, forme: [forma], proprieta: { tipo: c('tipo', 'sedia'), materiale: c('materiale', 'legno scuro'), ceto: c('ceto', 'ricco') } })
  const f = lavoro(ctx, p.codice, ctx.dati).forme[0] as any
  assert.ok(f.sagoma && f.sagoma.ricetta === 'sedia')
  assert.ok(f.sagoma.parti.imbottitura.materiale?.ricetta === 'tessuti', 'i cuscini prendono la stoffa dalla libreria')
  assert.match(f.sagoma.parti.intreccio.colore, /^#[0-9a-f]{6}$/)
  // ogni sagoma in legno prende il legno dalla libreria (lo sgabello era rimasto senza)
  for (const s of sagome()) {
    az('mondo3d.forma.proprieta', { progetto: p.codice, forme: [forma], proprieta: { tipo: c('tipo', s.tipo), materiale: c('materiale', 'legno chiaro') } })
    assert.ok((lavoro(ctx, p.codice, ctx.dati).forme[0] as any).materiale, `${s.nome} senza materiale`)
  }
})
