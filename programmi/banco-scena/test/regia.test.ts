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
  const n2: R.Notizia[] = []
  R.generaScena(ctx, 'angolo', (x) => n2.push(x))
  const f2 = await aspettaFine(n2)
  assert.ok(f2.tipo === 'fine' && f2.giaFatta); assert.equal(chiamate(codice), 1)
})

test('lusso nuovo: la stanza dello stesso seme si riusa, i mobili no', async () => {
  const { motore } = motoreFinto(); const ctx = contesto(motore)
  R.cambia(ctx, 'angolo', { seme: 5, lusso: 0.5 }); const n: R.Notizia[] = []
  R.generaScena(ctx, 'angolo', (x) => n.push(x)); await aspettaFine(n)
  const s = R.cambia(ctx, 'angolo', { lusso: 1 }); const n2: R.Notizia[] = []
  R.generaScena(ctx, 'angolo', (x) => n2.push(x)); await aspettaFine(n2)
  const stanza = n2.find((x) => x.tipo === 'pezzo' && x.nome === 'stanza')
  assert.ok(stanza && stanza.tipo === 'pezzo'); assert.equal(readFileSync(stanza.glb, 'utf8'), 'glb stanza lusso 0.5')
  assert.equal(s.ricetta.seme, 5)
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
