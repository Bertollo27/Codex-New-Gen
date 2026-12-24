// Prove delle copie datate (copie.ts): solo i file cambiati si copiano, gli uguali si collegano, niente copia se
// nulla è cambiato, pulizia 7 giorni tutte + 30 giorni l'ultima del giorno, regole dal file.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { mkdtempSync, mkdirSync, readFileSync, readdirSync, statSync, writeFileSync, utimesSync, existsSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { copiaDatata, copiaCheProtegge, copie, CARTELLA_COPIE } from '../src/copie.ts'

const cartella = () => {
  const d = mkdtempSync(join(tmpdir(), 'copie-'))
  mkdirSync(join(d, 'fascicoli', 'bd-1'), { recursive: true }); mkdirSync(join(d, 'fascicoli', 'bd-1', 'riconoscitore'), { recursive: true })
  writeFileSync(join(d, 'fascicoli', 'bd-1', 'scheletro.json'), '{"punti":18}')
  writeFileSync(join(d, 'fascicoli', 'bd-1', 'zone.json'), 'x'.repeat(5000))
  writeFileSync(join(d, 'fascicoli', 'bd-1', 'riconoscitore', 'grande.bin'), 'r')
  return d
}

test('copie datate: prima tutto, poi solo i cambiati (gli uguali collegati), niente copia se nulla cambia', async () => {
  const d = cartella(), t0 = new Date(2026, 11, 22, 10, 0)
  const a = await copiaDatata(d, 'ora', { escludi: ['riconoscitore'] }, t0)
  assert.equal(a.copiati, 2); assert.equal(a.collegati, 0)
  assert.ok(a.cartella!.endsWith('2026-12-22_10-00_ora'))
  assert.ok(!existsSync(join(a.cartella!, 'fascicoli', 'bd-1', 'riconoscitore')), 'le cartelle escluse restano fuori')
  assert.deepEqual(JSON.parse(readFileSync(join(d, CARTELLA_COPIE, 'regole.json'), 'utf8')).giorniTutte, 7)
  const b = await copiaDatata(d, 'ora', { escludi: ['riconoscitore'] }, new Date(2026, 11, 22, 11, 0))
  assert.equal(b.cartella, null, 'nulla cambiato: nessuna copia nuova')
  assert.equal(b.ultima, a.cartella, 'vale l\'ultima copia')
  assert.equal(copiaCheProtegge(b), a.cartella)
  assert.throws(() => copiaCheProtegge({ ...b, ultima: undefined }), /non tocco niente/)
  writeFileSync(join(d, 'fascicoli', 'bd-1', 'scheletro.json'), '{"punti":19}'); utimesSync(join(d, 'fascicoli', 'bd-1', 'scheletro.json'), new Date(), new Date(Date.now() + 5000))
  const c = await copiaDatata(d, 'chiusura', { escludi: ['riconoscitore'] }, new Date(2026, 11, 22, 12, 0))
  assert.equal(c.copiati, 1); assert.equal(c.collegati, 1); assert.equal(c.byteNuovi, 12)
  const z1 = statSync(join(a.cartella!, 'fascicoli', 'bd-1', 'zone.json')), z2 = statSync(join(c.cartella!, 'fascicoli', 'bd-1', 'zone.json'))
  assert.equal(z1.ino, z2.ino, 'il file uguale è lo stesso sul disco: zero spazio in più')
  assert.equal(readFileSync(join(a.cartella!, 'fascicoli', 'bd-1', 'scheletro.json'), 'utf8'), '{"punti":18}', 'la copia vecchia non cambia')
  assert.equal(readFileSync(join(c.cartella!, 'fascicoli', 'bd-1', 'scheletro.json'), 'utf8'), '{"punti":19}')
})

test('copie datate: tutte per 7 giorni, poi l\'ultima di ogni giorno fino a 30, durate dal file delle regole', async () => {
  const d = cartella()
  const cambia = (i: number) => { writeFileSync(join(d, 'fascicoli', 'bd-1', 'scheletro.json'), String(i)); utimesSync(join(d, 'fascicoli', 'bd-1', 'scheletro.json'), new Date(), new Date(Date.now() + i * 1000)) }
  let i = 0
  for (const g of [1, 2, 20]) for (const h of [9, 18]) { cambia(++i); await copiaDatata(d, 'ora', {}, new Date(2026, 10, g, h, 0)) }
  cambia(++i); const ultima = await copiaDatata(d, 'chiusura', {}, new Date(2026, 11, 5, 9, 0))
  // 5 dicembre: il 20 novembre ha 15 giorni (resta l'ultima del giorno), l'1 e il 2 novembre più di 30 (via);
  // le altre di quei giorni erano già state tolte dalle copie precedenti
  assert.deepEqual(ultima.tolte.sort(), ['2026-11-01_18-00_ora', '2026-11-02_18-00_ora', '2026-11-20_09-00_ora'])
  assert.deepEqual(await copie(d), ['2026-11-20_18-00_ora', '2026-12-05_09-00_chiusura'])
  // le durate si cambiano nel file
  writeFileSync(join(d, CARTELLA_COPIE, 'regole.json'), JSON.stringify({ giorniUnaAlGiorno: 10 }))
  cambia(++i); await copiaDatata(d, 'ora', {}, new Date(2026, 11, 5, 10, 0))
  assert.deepEqual(await copie(d), ['2026-12-05_09-00_chiusura', '2026-12-05_10-00_ora'])
  assert.ok(!readdirSync(join(d, CARTELLA_COPIE)).some((n) => n.endsWith('.tmp')))
})
