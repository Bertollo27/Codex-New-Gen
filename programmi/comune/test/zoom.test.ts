// Prove dello zoom a barra (pagina/zoom.ts): scala logaritmica, capi fermati, andata e ritorno, direzione tenuta.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { barraDaDistanza, distanzaDaBarra, PASSO_ROTELLA, passoRotella, portaADistanza, REGOLE_ZOOM } from '../src/pagina/zoom.ts'

test('zoom: la barra va da lontano (0) a vicino (1) e torna indietro uguale, per ogni grandezza', () => {
  for (const g of [0.02, 1.9, 40]) {
    assert.ok(Math.abs(distanzaDaBarra(0, g) - g * REGOLE_ZOOM.lontano) < 1e-9)
    assert.ok(Math.abs(distanzaDaBarra(1, g) - g * REGOLE_ZOOM.vicino) < 1e-9)
    for (const v of [0.1, 0.5, 0.93]) assert.ok(Math.abs(barraDaDistanza(distanzaDaBarra(v, g), g) - v) < 1e-9)
  }
  assert.equal(barraDaDistanza(1e6, 1), 0, 'oltre il lontano resta in fondo')
  assert.equal(barraDaDistanza(0, 1), 1, 'oltre il vicino resta in cima')
  // logaritmica: a metà barra la distanza è la media geometrica dei capi
  assert.ok(Math.abs(distanzaDaBarra(0.5, 1) - Math.sqrt(REGOLE_ZOOM.vicino * REGOLE_ZOOM.lontano)) < 1e-9)
})

test('zoom: la camera si avvicina al punto guardato tenendo la direzione', () => {
  const cam = { x: 3, y: 4, z: 0 }, guarda = { x: 0, y: 0, z: 0 }
  portaADistanza(cam, guarda, 1)
  assert.ok(Math.abs(cam.x - 0.6) < 1e-9 && Math.abs(cam.y - 0.8) < 1e-9 && cam.z === 0)
})

test('zoom: la rotella ha sempre lo stesso passo, che giri piano o in fretta (Nico 24/12)', () => {
  assert.equal(passoRotella(-100), PASSO_ROTELLA, 'su = più vicino')
  assert.equal(passoRotella(100), -PASSO_ROTELLA)
  assert.equal(passoRotella(-400), PASSO_ROTELLA, 'girata in fretta: non accelera')
  assert.equal(passoRotella(-120), PASSO_ROTELLA, 'scatti da 120 (alcuni mouse): uguale')
  assert.equal(passoRotella(-3, 1), PASSO_ROTELLA, 'a righe')
  assert.ok(Math.abs(passoRotella(-10) - PASSO_ROTELLA / 10) < 1e-12, 'touchpad: in proporzione')
  assert.equal(passoRotella(0), 0)
})
