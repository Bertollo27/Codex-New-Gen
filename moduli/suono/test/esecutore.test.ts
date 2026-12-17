// Prove dell'esecutore dal vivo (cantiere Direttore del distretto Suono): lettura SFZ, regole della resa, ciclo senza
// clic, musicisti. Con un campione sintetico (una sinusoide), così la prova non dipende dalla libreria sul pc2.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { leggiSfz } from '../cantieri/direttore/esecutore/sfz.ts'
import { pianoNota, type StrumentoSfz } from '../cantieri/direttore/esecutore/resa.ts'
import { rendi } from '../cantieri/direttore/esecutore/fuori-linea.ts'
import { cuciCiclo } from '../cantieri/direttore/esecutore/ciclo.ts'
import { esegui, musicista, seme } from '../cantieri/direttore/esecutore/musicisti.ts'

const SR = 22050
const SFZ = `// Prova — campioni sintetici
<control> default_path=campioni/
<global> ampeg_release=0.25
<group> lovel=1 hivel=48
<region> sample=pp_69.flac pitch_keycenter=69 lokey=60 hikey=80 tune=-10 volume=-6 loop_mode=loop_continuous loop_start=2205 loop_end=19845
<group> lovel=49 hivel=127
<region> sample=mf_69.flac pitch_keycenter=69 lokey=60 hikey=80 tune=0 volume=0 loop_mode=loop_continuous loop_start=2205 loop_end=19845
`
const nota = { file: 'x', cent: 10, cent_attacco: 30, attacco: 1000, pieno: 2205, fine_tenuta: 19845, tenuta: 0.5, volume_db: 0 }
const strumento = (): StrumentoSfz => ({ nome: 'prova', tipo: 'tenuto', sr: SR, regioni: leggiSfz(SFZ).regioni, note: { 'pp|69': { ...nota, file: 'pp_69.flac' }, 'mf|69': { ...nota, file: 'mf_69.flac', cent: 0, cent_attacco: 0 } } })
const seno = (hz: number, s: number) => Float32Array.from({ length: Math.round(s * SR) }, (_, i) => Math.sin(2 * Math.PI * hz * i / SR) * Math.min(1, i / 500, (s * SR - i) / 2000))
// frequenza da attraversamenti dello zero
const frequenza = (x: Float32Array, a: number, b: number) => { let n = 0; for (let i = a + 1; i < b; i++) if (x[i - 1] < 0 && x[i] >= 0) n++; return n / ((b - a) / SR) }

test('SFZ: fasce di velocità, intonazione, volume e ciclo dalla regione', () => {
  const { regioni, cartella, credito } = leggiSfz(SFZ)
  assert.equal(cartella, 'campioni/'); assert.match(credito, /Prova/)
  assert.equal(regioni.length, 2)
  assert.deepEqual([regioni[0].velMin, regioni[0].velMax, regioni[0].tune, regioni[0].volume, regioni[0].rilascio], [1, 48, -10, -6, 0.25])
  assert.deepEqual([regioni[1].velMin, regioni[1].cicloDa, regioni[1].cicloA, regioni[1].ciclo], [49, 2205, 19845, 'loop_continuous'])
})

test('R1-R2: la forza sceglie la regione; nota lunga col tune del corpo, nota corta con l\'intonazione dell\'attacco', () => {
  const s = strumento()
  const lunga = pianoNota(s, { midi: 69, inizio: 0, durata: 1, forza: 'pp' })
  assert.equal(lunga.file, 'pp_69.flac'); assert.ok(Math.abs(lunga.rate - 2 ** (-10 / 1200)) < 1e-9)
  const corta = pianoNota(s, { midi: 69, inizio: 0, durata: 0.2, forza: 'pp' })
  assert.ok(Math.abs(corta.rate - 2 ** (-30 / 1200)) < 1e-9)
  assert.equal(pianoNota(s, { midi: 81 - 9, inizio: 0, durata: 1, forza: 'ff' }).file, 'mf_69.flac')
  assert.ok(Math.abs(pianoNota(s, { midi: 72, inizio: 0, durata: 1, forza: 'mf' }).rate - 2 ** (3 / 12)) < 1e-9)
})

test('R3: una nota tenuta più lunga del campione suona tutta, intonata, senza buchi, poi la coda', () => {
  const s = strumento(), camp = new Map([['mf_69.flac', cuciCiclo(seno(440, 1), 2205, 19845, 2205)]])
  const p = pianoNota(s, { midi: 69, inizio: 0.1, durata: 3, forza: 'mf' })
  assert.equal(p.segmenti.length, 2)
  const x = rendi([p], camp, SR, 5)
  assert.ok(Math.abs(frequenza(x, SR * 1, SR * 3) - 440) < 2)
  // nessun buco: il volume a finestre di 20 ms non scende mai sotto metà fra 0,2 e 3 s
  const w = Math.round(0.02 * SR)
  for (let i = Math.round(0.2 * SR); i < 3 * SR; i += w) {
    let e = 0; for (let k = i; k < i + w; k++) e += x[k] * x[k]
    assert.ok(Math.sqrt(e / w) > 0.3, `buco a ${(i / SR).toFixed(2)} s`)
  }
})

test('R5: lo staccato finisce davvero (metà durata, spento a +160 ms)', () => {
  const p = pianoNota(strumento(), { midi: 69, inizio: 0, durata: 1, forza: 'mf', articolazione: 'staccato' })
  assert.ok(Math.abs(p.fine - 0.66) < 1e-9)
  assert.equal(p.segmenti[0].volume.at(-1)![1], 0)
})

test('R8: negli accordi ogni nota vale 1/√n; il volume della regione si applica', () => {
  const s = strumento()
  const uno = pianoNota(s, { midi: 69, inizio: 0, durata: 1, forza: 'pp' }).segmenti[0].volume[0][1]
  const tre = pianoNota(s, { midi: 69, inizio: 0, durata: 1, forza: 'pp', accordo: 3 }).segmenti[0].volume[0][1]
  assert.ok(Math.abs(uno - 10 ** (-6 / 20)) < 1e-9); assert.ok(Math.abs(tre - uno / Math.sqrt(3)) < 1e-9)
})

test('Ciclo cucito: al salto l\'onda continua senza scatto', () => {
  const x = seno(437.3, 1), y = cuciCiclo(x, 2205, 19845, 2205)
  // il salto da fine ciclo a inizio ciclo: differenza paragonabile a un passo normale dell'onda
  const passo = Math.max(...Array.from({ length: 200 }, (_, i) => Math.abs(x[5000 + i + 1] - x[5000 + i])))
  assert.ok(Math.abs(y[19844] - (y[2204] ?? 0)) <= passo * 1.5 || Math.abs(y[2205] - y[19844]) <= passo * 1.5)
})

test('E1-E2: i musicisti spostano gli attacchi di pochi millisecondi, il legato resta attaccato', () => {
  const r = seme(3), m = musicista('contrabbasso', r)
  assert.equal(m.posto, 0.014)
  const fuori = esegui(m, [{ midi: 40, inizio: 1, durata: 1, forza: 'mf' }, { midi: 41, inizio: 2, durata: 1, forza: 'mf', legatoIn: true }], r)
  assert.ok(Math.abs(fuori[0].inizio - 1.014) < 0.03)
  assert.equal(fuori[1].inizio, 2.014)
})
