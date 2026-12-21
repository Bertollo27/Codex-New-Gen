// Prove della libreria dei modelli: elenco per tipo, schede con commenti e voti, archivio, anteprime, confini.
import assert from 'node:assert/strict'
import { existsSync, mkdirSync, mkdtempSync, readFileSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { test } from 'node:test'
import { esegui } from '../src/laboratorio/azioni.ts'
import type { Libreria, Scheda } from '../src/laboratorio/libreria.ts'
import type { ModelloTavolo, Tavolo } from '../src/laboratorio/tavolo.ts'
import { cartellaLibreria } from '../src/programma/cartella-dati.ts'
import { codiceErrore, nuovo } from './aiuto.ts'

function libreria () {
  const r = mkdtempSync(join(tmpdir(), 'scultura-lib-'))
  const metti = (d: string, ff: string[]) => { mkdirSync(join(r, d), { recursive: true }); for (const f of ff) writeFileSync(join(r, d, f), 'x') }
  metti('originali/corpi-e-anatomia/anatomico-maschile', ['destro.glb', 'sinistro.glb', 'fondo.glb', 'LEGGIMI.txt'])
  metti('originali/corpi-e-anatomia/pelle-unica', ['uomo.glb'])
  metti('originali/creature/orco-da-immagine', ['orco.glb'])
  metti('originali/creature/orco-da-immagine/v3', ['orco-v3.glb'])
  metti('originali/creature/vuota', ['note.md'])
  metti('studio/01-umanoidi/guerriero', ['g.glb', 'g.livelli.glb', 'spada.glb'])
  return r
}
const ctxCon = () => ({ ...nuovo(), libreria: libreria() })

test('la libreria si sfoglia per tipo: una cartella = un modello, le sottocartelle con modelli sono modelli a sé', () => {
  const ctx = ctxCon(), l = esegui(ctx, 'libreria.sfoglia') as Libreria
  assert.equal(l.parte, 'originali'); assert.deepEqual(l.tipi, ['corpi-e-anatomia', 'creature'])
  assert.deepEqual(l.voci.map((v) => v.cartella), [
    'originali/corpi-e-anatomia/anatomico-maschile', 'originali/corpi-e-anatomia/pelle-unica',
    'originali/creature/orco-da-immagine', 'originali/creature/orco-da-immagine/v3'])
  assert.deepEqual(l.voci[0].file, ['destro.glb', 'fondo.glb', 'sinistro.glb'])
  assert.equal(l.voci[3].nome, 'orco-da-immagine · v3')
  const st = (esegui(ctx, 'libreria.sfoglia', { parte: 'studio' }) as Libreria).voci
  assert.equal(st.length, 1)
  assert.deepEqual(st[0].file, ['g.livelli.glb', 'spada.glb'], 'diviso dal dissettore: si carica la versione a livelli')
  assert.equal(st[0].livelli, true)
})

test('commenti sul modello e sui punti, voti generali e del punto, archivio: tutto nella scheda accanto ai file', () => {
  const ctx = ctxCon(), c = 'originali/corpi-e-anatomia/pelle-unica'
  esegui(ctx, 'libreria.commenta', { cartella: c, testo: 'Le spalle sono troppo strette' })
  let s = esegui(ctx, 'libreria.commenta', { cartella: c, testo: 'qui il solco è troppo profondo', voto: 2, punto: [0.1, 1.4, 0.05] }) as Scheda
  assert.equal(s.commenti.length, 2); assert.deepEqual(s.commenti[1].punto, [0.1, 1.4, 0.05]); assert.equal(s.commenti[1].voto, 2)
  s = esegui(ctx, 'libreria.vota', { cartella: c, voto: 4 }) as Scheda; assert.equal(s.voto, 4)
  const file = join(ctx.libreria, 'originali', 'corpi-e-anatomia', 'pelle-unica', '_scheda.json')
  assert.equal(JSON.parse(readFileSync(file, 'utf8')).voto, 4)
  let v = (esegui(ctx, 'libreria.sfoglia') as Libreria).voci.find((x) => x.cartella === c)!
  assert.deepEqual([v.voto, v.commenti, v.punti, v.archiviato], [4, 2, 1, false])
  esegui(ctx, 'libreria.archivia', { cartella: c, archiviato: true })
  v = (esegui(ctx, 'libreria.sfoglia') as Libreria).voci.find((x) => x.cartella === c)!
  assert.equal(v.archiviato, true)
  assert.ok(existsSync(join(ctx.libreria, 'originali', 'corpi-e-anatomia', 'pelle-unica', 'uomo.glb')), 'archiviare non tocca i file')
  s = esegui(ctx, 'libreria.togliCommento', { cartella: c, id: 1 }) as Scheda; assert.deepEqual(s.commenti.map((x) => x.id), [2])
  s = esegui(ctx, 'libreria.vota', { cartella: c, voto: null }) as Scheda; assert.equal(s.voto, undefined)
  assert.equal(codiceErrore(() => esegui(ctx, 'libreria.vota', { cartella: c, voto: 6 })), 'BC-0001')
  assert.equal(codiceErrore(() => esegui(ctx, 'libreria.commenta', { cartella: c, testo: '  ' })), 'BC-0001')
})

test('un modello della libreria va sul tavolo con tutti i suoi file e ricorda da dove viene', async () => {
  const ctx = ctxCon(), t = esegui(ctx, 'tavolo.nuovo') as Tavolo
  const m = await esegui(ctx, 'libreria.metti', { tavolo: t.codice, cartella: 'originali/corpi-e-anatomia/anatomico-maschile' }) as ModelloTavolo
  assert.equal(m.nome, 'anatomico-maschile'); assert.equal(m.file.length, 3); assert.equal(m.libreria, 'originali/corpi-e-anatomia/anatomico-maschile')
  assert.equal((esegui(ctx, 'tavolo.leggi', { tavolo: t.codice }) as Tavolo).modelli[0].libreria, m.libreria)
})

test('anteprime solo WebP, e mai fuori dalla libreria', () => {
  const ctx = ctxCon(), c = 'originali/creature/orco-da-immagine'
  const webp = new Uint8Array([...Buffer.from('RIFF'), 8, 0, 0, 0, ...Buffer.from('WEBPVP8 ')])
  assert.equal(esegui(ctx, 'libreria.salvaAnteprima', { cartella: c, byte: webp }), true)
  assert.deepEqual([...(esegui(ctx, 'libreria.anteprima', { cartella: c }) as Uint8Array)], [...webp])
  assert.equal((esegui(ctx, 'libreria.sfoglia') as Libreria).voci.find((v) => v.cartella === c)!.anteprima, true)
  assert.equal(codiceErrore(() => esegui(ctx, 'libreria.salvaAnteprima', { cartella: c, byte: new Uint8Array(20) })), 'BS-0017')
  for (const fuori of ['../segreti', 'originali/../../x', 'C:\\Windows', '/etc', 'altro/cartella', ''])
    assert.equal(codiceErrore(() => esegui(ctx, 'libreria.scheda', { cartella: fuori })), 'BS-0017', fuori)
  assert.equal(codiceErrore(() => esegui(nuovo(), 'libreria.sfoglia')), 'BS-0017')
})

test('la libreria sta accanto ai dati se impostazioni.json non dice altro', () => {
  const u = mkdtempSync(join(tmpdir(), 'scultura-utente-'))
  assert.equal(cartellaLibreria(undefined, u, join('D:', 'NG-3D', 'banco-scultura')), join('D:', 'NG-3D', 'libreria'))
  writeFileSync(join(u, 'impostazioni.json'), JSON.stringify({ libreria: '/srv/libreria' }))
  assert.equal(cartellaLibreria(undefined, u, '/x/dati'), '/srv/libreria')
  assert.equal(cartellaLibreria('/prova', u, '/x/dati'), '/prova')
})
