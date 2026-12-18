// Regola delle micropause (Nico 18/12/2026): le note legate non lasciano silenzio fra una battuta e l'altra.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { lega, ANTICIPO, type BattutaDaSuonare } from '../cantieri/direttore/esecutore/legature.ts'
import { Improvvisatore, MOOD, STRUMENTO } from '../cantieri/compositore/improvvisatore/improvvisatore.ts'
import { strumentiDelMood } from '../server/vivo.ts'

const nota = (t: number, d: number, articolazione: 'legato' | 'staccato' | 'normale' = 'legato', strato = 'bordone', midi = 48) => ({ strumento: 'violoncello', midi, t, d, vel: 80, articolazione, strato })

test('una nota legata che riparte dove finisce la precedente entra legata e un filo prima, anche fra battute', () => {
  const fine = new Map<string, number>()
  const b1: BattutaDaSuonare = { durata: 2, note: [nota(0, 1), nota(1, 1, 'legato', 'bordone', 50), { ...nota(0, 2), strato: 'altro' }] }
  const b2: BattutaDaSuonare = { durata: 2, note: [nota(0, 2), { ...nota(0, 2), midi: 55 }, nota(0, 0.5, 'staccato', 'altro')] }
  const x1 = lega(b1, 10, fine), x2 = lega(b2, 12, fine)
  assert.equal(x1[0].legatoIn, false)
  const seconda = x1.find((n) => n.midi === 50)!
  assert.ok(seconda.legatoIn); assert.equal(seconda.inizio, 11 - ANTICIPO); assert.equal(seconda.durata, 1 + ANTICIPO)
  // nella battuta dopo l'accordo del bordone entra legato in tutte le sue voci
  assert.deepEqual(x2.filter((n) => n.articolazione === 'legato').map((n) => n.legatoIn), [true, true])
  // lo staccato non si lega
  assert.equal(x2.find((n) => n.articolazione === 'staccato')!.legatoIn, false)
  // dopo un buco vero non c'è legatura
  assert.equal(lega({ durata: 2, note: [nota(0.5, 1)] }, 14, fine)[0].legatoIn, false)
})

test("l'improvvisatore scrive le note legate per tutto il loro valore", () => {
  const cap = Object.fromEntries([...new Set(Object.values(STRUMENTO))].map((s) => [s, { basso: 24, alto: 108, tipo: 'tenuto' as const }]))
  const imp = new Improvvisatore(cap, 5); imp.imposta('solenne', 70)
  let tocca = 0
  for (let i = 0; i < 16; i++) { const b = imp.battuta(); for (const n of b.note) if (n.articolazione === 'legato' && Math.abs(n.t + n.d - b.durata) < 0.01) tocca++ }
  assert.ok(tocca > 0, 'nessuna nota legata arriva alla fine della battuta')
})

test('ogni mood sa quali strumenti caricare prima', () => {
  for (const m of Object.keys(MOOD)) assert.ok(Array.isArray(strumentiDelMood(m)))
})
