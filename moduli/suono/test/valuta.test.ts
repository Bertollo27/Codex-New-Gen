// Prove delle sezioni da votare: Inizia e Stop sulle battute sentite, voto 1-10 con la nota, file per il gusto.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { mkdirSync, writeFileSync, mkdtempSync, readdirSync, readFileSync } from 'node:fs'
import { join } from 'node:path'
import { tmpdir } from 'node:os'
import { esegui } from '../server/azioni.ts'
import { _azzera, FORMATO, type Valutazione } from '../server/valuta.ts'

function prepara() {
  const dati = mkdtempSync(join(tmpdir(), 'suono-voto-')), lib = join(dati, 'suono', 'libreria-sfz', 'violino')
  mkdirSync(lib, { recursive: true })
  writeFileSync(join(lib, 'violino.sfz'), '// Violino — prova\n<control> default_path=campioni/\n<group> lovel=1 hivel=127\n<region> sample=mf_69.flac pitch_keycenter=69 lokey=40 hikey=100 tune=0 volume=0\n')
  writeFileSync(join(lib, 'violino.json'), JSON.stringify({ nome: 'violino', titolo: 'Violino', tipo: 'tenuto', sr: 44100, credito: 'prova', note: {} }))
  delete process.env.SUONO_LIBRERIA
  _azzera()
  return { dati }
}
const nuovo = async (ctx: { dati: string }) => { await esegui(ctx, 'suono.vivo.riparti', {}) }
type B = { battute: { n: number }[] }

test('una sezione votata si salva intera, con le battute sentite, i cambi di mood e la nota', async () => {
  const ctx = prepara(); await nuovo(ctx)
  await esegui(ctx, 'suono.vivo.imposta', { mood: 'sereno', tensione: 30, modo: 'netto' })
  const prime = await esegui(ctx, 'suono.vivo.battute', { quante: 4 }) as B
  assert.deepEqual(prime.battute.map((b) => b.n), [1, 2, 3, 4])
  await esegui(ctx, 'suono.gusto.inizia', { battuta: 2 })
  await assert.rejects(async () => esegui(ctx, 'suono.gusto.vota', { voto: 7 }), /Stop/)
  await esegui(ctx, 'suono.vivo.imposta', { mood: 'cupo', tensione: 70 })
  await esegui(ctx, 'suono.vivo.battute', { quante: 8 })
  await esegui(ctx, 'suono.vivo.battute', { quante: 8 })
  const s = await esegui(ctx, 'suono.gusto.ferma', { battuta: 15 }) as { chiusa: { battute: number } }
  assert.equal(s.chiusa.battute, 14)
  await assert.rejects(async () => esegui(ctx, 'suono.gusto.vota', { voto: 11 }), /da 1 a 10/)
  const v = await esegui(ctx, 'suono.gusto.vota', { voto: 8, nota: '  bello il passaggio al cupo  ' }) as { voto: number; nota: string }
  assert.equal(v.voto, 8); assert.equal(v.nota, 'bello il passaggio al cupo')
  const dir = join(ctx.dati, 'suono', 'gusto', 'valutazioni'), f = readdirSync(dir)
  assert.equal(f.length, 1)
  const file = JSON.parse(readFileSync(join(dir, f[0]), 'utf8')) as Valutazione
  assert.equal(file.formato, FORMATO)
  assert.deepEqual(file.battute.map((b) => b.n), Array.from({ length: 14 }, (_, i) => i + 2))
  assert.ok(file.battute.every((b) => b.note.length >= 0 && typeof b.tensione === 'number' && b.mood))
  assert.ok(file.richieste.some((r) => r.mood === 'cupo' && r.tensione === 70))
  assert.equal(file.riassunto.battute, 14)
  assert.ok(file.secondi > 0)
  const elenco = await esegui(ctx, 'suono.gusto.valutazioni', {}) as { voto: number }[]
  assert.deepEqual(elenco.map((x) => x.voto), [8])
  assert.deepEqual(await esegui(ctx, 'suono.gusto.stato', {}), { aperta: null, chiusa: null })
})

test('si può scartare una sezione e non se ne aprono due insieme', async () => {
  const ctx = prepara()
  await esegui(ctx, 'suono.vivo.battute', { quante: 2 })
  await esegui(ctx, 'suono.gusto.inizia', { battuta: null })
  await assert.rejects(async () => esegui(ctx, 'suono.gusto.inizia', {}), /già aperta/)
  await esegui(ctx, 'suono.gusto.scarta', {})
  await assert.rejects(async () => esegui(ctx, 'suono.gusto.ferma', {}), /Nessuna sezione/)
  assert.deepEqual(await esegui(ctx, 'suono.gusto.valutazioni', {}), [])
})

test('nella card: note corrette, commenti a ogni livello e partitura MusicXML', async () => {
  const ctx = prepara(); await nuovo(ctx)
  await esegui(ctx, 'suono.vivo.imposta', { mood: 'nobile', tensione: 100, modo: 'netto' })
  await esegui(ctx, 'suono.gusto.inizia', { battuta: 1 })
  // l'improvvisatore parte da un seme che cambia: si scrivono battute finché una ha almeno due note
  type R = { battute: { n: number; note: { midi: number }[] }[] }
  let b: R['battute'][number] | undefined, ultima = 0
  for (let k = 0; k < 64 && (!b || ultima < 6); k++) { const x = (await esegui(ctx, 'suono.vivo.battute', { quante: 1 }) as R).battute[0]; ultima = x.n; b ??= x.note.length >= 2 ? x : undefined }
  assert.ok(b, 'nessuna battuta con due note')
  await esegui(ctx, 'suono.gusto.ferma', { battuta: ultima })
  type V = { battute: { n: number; note: { midi: number; originale: number; corretta: boolean; tolta: boolean }[] }[]; commenti: { id: number; da: number | null; nota: number | null; voto: number | null }[]; partitura: string; correzioni: number }
  let v = await esegui(ctx, 'suono.gusto.correggi', { battuta: b.n, nota: 0, midi: b.note[0].midi + 2 }) as V
  let n = v.battute.find((x) => x.n === b.n)!.note[0]
  assert.equal(n.midi, b.note[0].midi + 2); assert.equal(n.originale, b.note[0].midi); assert.ok(n.corretta)
  v = await esegui(ctx, 'suono.gusto.correggi', { battuta: b.n, nota: 1, midi: null }) as V
  assert.ok(v.battute.find((x) => x.n === b.n)!.note[1].tolta)
  v = await esegui(ctx, 'suono.gusto.correggi', { battuta: b.n, nota: 1, ripristina: true }) as V
  assert.equal(v.correzioni, 1)
  await esegui(ctx, 'suono.gusto.commenta', { testo: 'troppo pieno' })
  await esegui(ctx, 'suono.gusto.commenta', { da: 3, a: 2, strumento: 'violino', voto: 4, testo: 'qui stride' })
  v = await esegui(ctx, 'suono.gusto.commenta', { da: b.n, a: b.n, strumento: 'violino', nota: 0, voto: 9 }) as V
  assert.deepEqual(v.commenti.map((c) => [c.da, c.nota, c.voto]), [[null, null, null], [2, null, 4], [b.n, 0, 9]])
  await assert.rejects(async () => esegui(ctx, 'suono.gusto.commenta', { da: 1, a: 3, nota: 0, testo: 'x' }), /battuta/)
  await assert.rejects(async () => esegui(ctx, 'suono.gusto.commenta', { testo: '  ' }), /nota o dai un voto/)
  v = await esegui(ctx, 'suono.gusto.togli', { id: 1 }) as V
  assert.equal(v.commenti.length, 2)
  assert.match(v.partitura, /<score-partwise/); assert.match(v.partitura, /<part-name>Violino<\/part-name>/)
  assert.equal((v.partitura.match(/<measure /g) ?? []).length, ultima)
  await esegui(ctx, 'suono.gusto.vota', { voto: 6, nota: 'ok' })
  const dir = join(ctx.dati, 'suono', 'gusto', 'valutazioni')
  const file = JSON.parse(readFileSync(join(dir, readdirSync(dir)[0]), 'utf8')) as Valutazione
  assert.equal(file.correzioni.length, 1); assert.equal(file.commenti.length, 2)
  assert.equal(file.battute.find((x) => x.n === b.n)!.note[0].midi, b.note[0].midi, 'nel file resta la nota originale')
})

test('ogni battuta della partitura riempie il suo metro', async () => {
  const { partitura } = await import('../server/partitura.ts')
  const note = [{ strumento: 'flauto', midi: 72, t: 0, d: 0.7, vel: 80, articolazione: 'normale' as const, strato: 'm' }, { strumento: 'flauto', midi: 76, t: 0.3, d: 2, vel: 80, articolazione: 'normale' as const, strato: 'm' }]
  const xml = partitura([{ n: 1, durata: 2, metro: '6/8', mood: 'Sereno', tensione: 30, note }, { n: 2, durata: 2, metro: '4/4', mood: 'Sereno', tensione: 30, note }], 'prova')
  for (const [i, m] of [...xml.matchAll(/<measure [^>]*>(.*?)<\/measure>/g)].entries()) {
    const somma = [...m[1].matchAll(/<note>(?:(?!<chord\/>).)*?<duration>(\d+)<\/duration>/g)].reduce((s, x) => s + Number(x[1]), 0)
    assert.equal(somma, i === 0 ? 12 : 16, `battuta ${i + 1}`)
  }
})

test('gli strumenti spenti non suonano più e la scelta resta sul PC', async () => {
  const ctx = prepara()
  const flauto = join(ctx.dati, 'suono', 'libreria-sfz', 'flauto'); mkdirSync(flauto, { recursive: true })
  writeFileSync(join(flauto, 'flauto.sfz'), '// Flauto — prova\n<control> default_path=campioni/\n<group> lovel=1 hivel=127\n<region> sample=mf_72.flac pitch_keycenter=72 lokey=55 hikey=100 tune=0 volume=0\n')
  writeFileSync(join(flauto, 'flauto.json'), JSON.stringify({ nome: 'flauto', titolo: 'Flauto', tipo: 'tenuto', sr: 44100, credito: 'prova', note: {} }))
  await esegui(ctx, 'suono.vivo.riparti', {})
  const voci = await esegui(ctx, 'suono.vivo.usabile', { strumento: 'violino', usabile: false }) as { nome: string; usabile: boolean }[]
  assert.deepEqual(voci.map((x) => [x.nome, x.usabile]), [['flauto', true], ['violino', false]])
  await esegui(ctx, 'suono.vivo.imposta', { mood: 'festoso', tensione: 90, modo: 'netto' })
  const r = await esegui(ctx, 'suono.vivo.battute', { quante: 8 }) as { strumenti: string[] }
  assert.ok(!r.strumenti.includes('violino'))
  assert.deepEqual(JSON.parse(readFileSync(join(ctx.dati, 'suono', 'strumenti-usabili.json'), 'utf8')), { spenti: ['violino'] })
  await esegui(ctx, 'suono.vivo.usabile', { strumento: 'violino', usabile: true })
})
