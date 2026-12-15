// «Aggiorna NG»: il server si riavvia solo quando cambia qualcosa che usa, l'interfaccia si ricostruisce solo se serve.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { serveRiavvio, serveCostruire } from '../server/sistema/aggiorna.ts'
import { catalogo } from '../server/azioni/indice.ts'

test('solo interfaccia, documenti e prove: niente riavvio', () => {
  assert.equal(serveRiavvio(['client/src/App.tsx', 'docs/pezzi.md', 'test/x.test.ts', 'specs/008/spec.md', 'README.md']), false)
})
test('server, codice condiviso o dipendenze: riavvio', () => {
  assert.equal(serveRiavvio(['client/src/App.tsx', 'server/avvio.ts']), true)
  assert.equal(serveRiavvio(['condiviso/tipi.ts']), true)
  assert.equal(serveRiavvio(['package-lock.json']), true)
})
test('l\'interfaccia si ricostruisce quando cambiano lei, il condiviso o le dipendenze', () => {
  assert.equal(serveCostruire(['server/avvio.ts', 'docs/a.md']), false)
  assert.equal(serveCostruire(['client/src/stile.css']), true)
  assert.equal(serveCostruire(['condiviso/tipi.ts']), true)
  assert.equal(serveCostruire(['package.json']), true)
})
test('le azioni del programma sono nel catalogo', () => {
  const nomi = catalogo().map((a) => a.nome)
  for (const n of ['programma.stato', 'programma.novita', 'programma.aggiorna', 'programma.letto']) assert.ok(nomi.includes(n), n)
})
