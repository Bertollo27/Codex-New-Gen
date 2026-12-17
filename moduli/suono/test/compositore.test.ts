// Prove del compositore (cantiere Compositore del distretto Suono): dal clima al mood, tutti gli strati scritti con la
// loro soglia, note nella forma che l'esecutore legge, partitura DO11 valida. Capacità sintetiche: niente libreria.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { Compositore, moodDelClima, type Clima } from '../cantieri/compositore/compositore.ts'
import { musicXml, foglioDirettore, figure, dinamica } from '../cantieri/compositore/do11.ts'
import { STRUMENTO, type Capacita } from '../cantieri/compositore/improvvisatore/improvvisatore.ts'

const COLPI = new Set(['tamburo-a-cornice', 'darbuka', 'tamburello', 'rullante', 'gran-cassa', 'timpani', 'piatti', 'gong', 'legni', 'triangolo', 'crotali'])
const cap: Record<string, Capacita> = Object.fromEntries([...new Set(Object.values(STRUMENTO))].map((s) => [s, COLPI.has(s)
  ? { basso: 36, alto: 60, tipo: 'colpi' as const, colpi: { colpo: { tasto: 36 }, 'colpo-1': { tasto: 37 }, rullo: { tasto: 38 } } }
  : { basso: s.includes('contrabbasso') || s.includes('violoncello') || s === 'fagotto' || s === 'tuba' ? 28 : 48, alto: 96, tipo: (s.includes('pizz') || s === 'pianoforte' || s === 'chitarra' || s === 'campanelli' ? 'spegne' : 'tenuto') as 'spegne' | 'tenuto' }]))

test('clima → mood: umore, colore e tensione scelgono la parola giusta', () => {
  assert.equal(moodDelClima({ umore: 70, tensione: 50, colore: 'rustico' }).mood, 'allegro')
  assert.equal(moodDelClima({ umore: -70, tensione: 55, colore: 'cupo' }).mood, 'cupo')
  assert.equal(moodDelClima({ umore: 10, tensione: 90, colore: 'marziale' }).mood, 'epico')
  assert.equal(moodDelClima({ umore: 0, tensione: 40, colore: 'sacro' }).mood, 'solenne')
  assert.throws(() => moodDelClima({ umore: 0, tensione: 0, colore: 'rosa' as Clima['colore'] }))
})

test('una sezione intera, con TUTTI gli strati e la loro soglia, anche a tensione bassa', () => {
  const c = new Compositore(cap, 7), s = c.sezione({ umore: 70, tensione: 10, colore: 'rustico' })
  assert.equal(s.brano, 'taverna'); assert.ok(s.battute.length >= 4)
  assert.equal(s.tonica, 7); assert.equal(s.modo, 'maggiore'); assert.ok(Math.abs(s.battito * 2 - s.battute[0].durata) < 1e-9, 'due battiti (semiminime puntate) nel 6/8')
  assert.ok(s.battute.every((b) => b.sezione === s.sezione && b.brano === 'taverna'))
  const scritti = new Set(s.battute.flatMap((b) => b.note.map((n) => n.strato)))
  const sopra = s.strati.filter((l) => l.soglia > 10)
  assert.ok(sopra.length >= 3, 'strati sopra la tensione presenti')
  assert.ok(sopra.some((l) => scritti.has(l.nome)), 'anche gli strati sopra la soglia hanno note')
  for (const b of s.battute) for (const n of b.note) {
    assert.ok(n.t >= 0 && n.t < b.durata + 1e-6 && n.d > 0 && n.vel >= 1 && n.vel <= 127)
    assert.ok(cap[n.strumento], `strumento della libreria: ${n.strumento}`)
    assert.ok(['legato', 'staccato', 'normale'].includes(n.articolazione))
  }
})

test('il clima cambia → il brano cambia a inizio sezione; stesso seme → stessa musica', () => {
  const a = new Compositore(cap, 3), b = new Compositore(cap, 3)
  const s1 = a.sezione({ umore: 70, tensione: 40, colore: 'rustico' }), s2 = a.sezione({ umore: -70, tensione: 60, colore: 'cupo' })
  assert.equal(s2.brano, 'cripta'); assert.equal(s2.battute[0].indice, 0)
  assert.deepEqual(b.sezione({ umore: 70, tensione: 40, colore: 'rustico' }).battute, s1.battute)
})

test('figure: durate spezzate in figure scrivibili, legate', () => {
  assert.deepEqual(figure(8, 2).map((f) => f.tipo), ['whole'])
  assert.deepEqual(figure(5, 2).map((f) => [f.tipo, f.punto]), [['half', false], ['eighth', false]])
  assert.deepEqual(figure(3, 4).map((f) => [f.tipo, f.punto]), [['eighth', true]])
  assert.equal(dinamica(30), 'pp'); assert.equal(dinamica(110), 'ff')
})

test('partitura DO11: un rigo per strumento, battute piene, lettere di sezione, foglio del direttore', () => {
  const c = new Compositore(cap, 11), clima: Clima = { umore: 30, tensione: 50, colore: 'naturale' }
  const ss = [c.sezione(clima), c.sezione(clima)], xml = musicXml(ss, 'Prova')
  assert.match(xml, /^<\?xml/); assert.match(xml, /<score-partwise version="4.0">/)
  const parti = [...xml.matchAll(/<part id="(P\d+)">([\s\S]*?)<\/part>/g)]
  const strumenti = new Set(ss.flatMap((s) => s.battute.flatMap((b) => b.note.map((n) => n.strumento))))
  assert.equal(parti.length, strumenti.size)
  const nb = ss.reduce((t, s) => t + s.battute.length, 0)
  for (const [, , corpo] of parti) {
    const misure = [...corpo.matchAll(/<measure number="\d+">([\s\S]*?)<\/measure>/g)]
    assert.equal(misure.length, nb)
    const div = Number(/<divisions>(\d+)<\/divisions>/.exec(corpo)![1]), beats = Number(/<beats>(\d+)<\/beats>/.exec(corpo)![1]), unit = Number(/<beat-type>(\d+)<\/beat-type>/.exec(corpo)![1])
    for (const [, m] of misure) {
      const durate = [...m.matchAll(/<note>(<chord\/>)?[\s\S]*?<duration>(\d+)<\/duration>/g)].filter((x) => !x[1]).reduce((t, x) => t + Number(x[2]), 0)
      assert.equal(durate, beats * div * 4 / unit, 'battuta piena')
    }
  }
  assert.equal((xml.match(/<rehearsal>/g) ?? []).length, 2)
  const f = foglioDirettore(ss, clima)
  assert.equal(f.sezioni.length, 2); assert.ok(f.bpm > 30 && f.bpm < 240); assert.match(f.tonalita, /(maggiore|minore)$/)
  assert.ok(f.ruoli.every((r) => ['melodia', 'controcanto', 'organum', 'armonia', 'basso', 'bordone', 'tappeto', 'ritmo', 'accento'].includes(r.ruolo)))
  assert.ok(f.ruoli.some((r) => !r.suona) && f.ruoli.some((r) => r.suona))
})
