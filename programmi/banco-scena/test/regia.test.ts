// Prove della regia con un motore finto: genera, rimostra senza rigenerare, ferma la vecchia, errori leggibili.
import assert from 'node:assert/strict'
import { existsSync, readFileSync } from 'node:fs'
import { join } from 'node:path'
import { test } from 'node:test'
import * as R from '../src/laboratorio/regia.ts'
import { aspettaFine, contesto, motoreFinto } from './aiuto.ts'

const chiamate = (codice: string) => existsSync(join(codice, 'chiamate.txt')) ? readFileSync(join(codice, 'chiamate.txt'), 'utf8').trim().split('\n').length : 0

test('scena nuova: angolo, lusso a metà, seme a caso; si ricorda', () => {
  const ctx = contesto(motoreFinto().motore)
  const s = R.scena(ctx, 'angolo')
  assert.equal(s.nome, 'Angolo di stanza'); assert.equal(s.ricetta.id, 'angolo'); assert.equal(s.ricetta.lusso, 0.5)
  assert.deepEqual(R.scena(ctx, 'angolo'), s)
  assert.equal(R.nuovaChiave(ctx), 'angolo-2'); assert.equal(R.scena(ctx, 'angolo-2').ricetta.id, 'angolo')
  assert.throws(() => R.scena(ctx, '../x'), (e: Error & { codice?: string }) => e.codice === 'SC-0002')
})

test('genera: pezzi in ordine, fine, fatto.json; la seconda volta si rimostra senza motore', async () => {
  const { motore, codice } = motoreFinto(); const ctx = contesto(motore)
  R.cambia(ctx, 'angolo', { seme: 42, lusso: 0.2 })
  const n: R.Notizia[] = []
  R.generaScena(ctx, 'angolo', (x) => n.push(x))
  const f = await aspettaFine(n)
  assert.equal(f.tipo, 'fine')
  assert.deepEqual(n.filter((x) => x.tipo === 'pezzo').map((x) => x.tipo === 'pezzo' && x.nome), ['stanza', 'tavolo', 'sedia'])
  assert.equal(JSON.parse(readFileSync(join(codice, 'chiamate.txt'), 'utf8')).lusso, 0.2)
  // sempre in modalità banco, con la cache del motore fra i dati del banco
  assert.deepEqual(JSON.parse(readFileSync(join(codice, 'ambiente.json'), 'utf8')), { banco: '1', cache: join(ctx.dati, 'cache-motore') })
  const n2: R.Notizia[] = []
  R.generaScena(ctx, 'angolo', (x) => n2.push(x))
  const f2 = await aspettaFine(n2)
  assert.ok(f2.tipo === 'fine' && f2.giaFatta); assert.equal(chiamate(codice), 1)
})

test('seme «nuovo» cambia il seme; un cambio durante la generazione ferma la vecchia', async () => {
  const { motore } = motoreFinto('lento'); const ctx = contesto(motore)
  const prima = R.cambia(ctx, 'angolo', { seme: 9 }).ricetta.seme
  const n: R.Notizia[] = []
  R.generaScena(ctx, 'angolo', (x) => n.push(x))
  await new Promise((ok) => setTimeout(ok, 400))
  const s = R.cambia(ctx, 'angolo', { seme: 'nuovo' }); assert.notEqual(s.ricetta.seme, prima)
  R.generaScena(ctx, 'angolo', (x) => n.push(x))
  const f = await aspettaFine(n)
  assert.equal(f.tipo, 'fine'); assert.equal(f.ricetta.seme, s.ricetta.seme, 'arriva solo la fine della nuova')
  await new Promise((ok) => setTimeout(ok, 300))
  assert.equal(n.filter((x) => x.tipo === 'fine').length, 1)
})

test('motore rotto o senza pezzi: errore leggibile, niente fatto.json', async () => {
  for (const c of ['rotto', 'muto']) {
    const ctx = contesto(motoreFinto(c).motore); const n: R.Notizia[] = []
    R.generaScena(ctx, 'angolo', (x) => n.push(x))
    const f = await aspettaFine(n)
    assert.equal(f.tipo, 'errore', c)
    if (c === 'rotto') assert.match(f.tipo === 'errore' ? f.messaggio : '', /codice 3.*niente bpy/s)
  }
})

test('motore mancante: errore SC-0003 come notizia; glb fuori dalla cartella rifiutato', () => {
  const ctx = contesto({ python: process.execPath, codice: '/non/esiste', script: 'catena.py' }); const n: R.Notizia[] = []
  R.generaScena(ctx, 'angolo', (x) => n.push(x))
  assert.equal(n[0]?.tipo, 'errore'); assert.match(n[0]?.tipo === 'errore' ? n[0].messaggio : '', /Motore non trovato/)
  assert.throws(() => R.leggiGlb(ctx, '/etc/passwd.glb'), (e: Error & { codice?: string }) => e.codice === 'SC-0004')
})

test('messaggio quando il motore si ferma: dove, perché in una riga, file dei dettagli', () => {
  const coda = 'Traceback (most recent call last):\n  File "stanza.py", line 40, in <module>\nFileNotFoundError: [Errno 2] No such file: dati-studi/ambienti/E2231.json\nAltro rumore'
  const m = R.messaggioErrore({ codice: 1, coda }, [], '/x/errore.txt')
  assert.match(m, /^Il motore si è fermato prima del primo pezzo \(codice 1\)\.\nFileNotFoundError: .*E2231\.json\nDettagli: \/x\/errore\.txt$/)
  assert.match(R.messaggioErrore({ codice: 2, coda: 'boh' }, ['stanza', 'sedia', 'sedia'], 'f'), /dopo stanza, sedia \(codice 2\)\.\nboh/)
})

test('scelte: si salvano, null le toglie; avvisi del motore come notizia e di nuovo quando la scena si rimostra', async () => {
  const { motore, codice } = motoreFinto(); const ctx = contesto(motore)
  let s = R.cambia(ctx, 'angolo', { seme: 7, lusso: 1, scelte: { 'sedute.composizione': 'panche' } })
  assert.deepEqual(s.ricetta.scelte, { 'sedute.composizione': 'panche' })
  const n: R.Notizia[] = []
  R.generaScena(ctx, 'angolo', (x) => n.push(x)); await aspettaFine(n)
  assert.deepEqual(n.filter((x) => x.tipo === 'avviso').map((x) => x.tipo === 'avviso' && x.testo), ['Mobili compenetrati: sedia 3 e tavolo'])
  assert.deepEqual(JSON.parse(readFileSync(join(codice, 'chiamate.txt'), 'utf8')).sedute, { composizione: 'panche' })
  const n2: R.Notizia[] = []
  R.generaScena(ctx, 'angolo', (x) => n2.push(x)); const f2 = await aspettaFine(n2)
  assert.ok(f2.tipo === 'fine' && f2.giaFatta); assert.equal(n2.filter((x) => x.tipo === 'avviso').length, 1)
  s = R.cambia(ctx, 'angolo', { scelte: { 'sedute.composizione': null } })
  assert.equal(s.ricetta.scelte, undefined)
})
