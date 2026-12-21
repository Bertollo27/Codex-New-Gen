// Prove della porta di Claude e del cassetto degli script, su cartelle temporanee vere.
import assert from 'node:assert/strict'
import { execFileSync } from 'node:child_process'
import { existsSync, mkdirSync, mkdtempSync, readFileSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { test } from 'node:test'
import * as P from '../src/laboratorio/porta.ts'
import * as S from '../src/laboratorio/script.ts'
import { codiceErrore, nuovo } from './aiuto.ts'

test('la porta legge i comandi in ordine, scrive l\'esito e tiene il comando fra i fatti', () => {
  const ctx = nuovo(); P.preparaPorta(ctx)
  const { entrata, uscita, fatti } = P.cartelle(ctx)
  writeFileSync(join(entrata, '002-metti.json'), JSON.stringify({ comando: 'tavolo.metti', dati: { tavolo: 'TAV-0001' } }))
  writeFileSync(join(entrata, '001-foto.json'), '\uFEFF' + JSON.stringify({ comando: 'finestra.foto' }))
  writeFileSync(join(entrata, 'leggimi.txt'), 'x')
  assert.deepEqual(P.inAttesa(ctx), ['001-foto', '002-metti'])
  assert.deepEqual(P.leggiComando(ctx, '001-foto'), { nome: '001-foto', comando: 'finestra.foto', dati: {} })
  P.chiudi(ctx, '001-foto', { ok: true, valore: 1 })
  assert.deepEqual(P.inAttesa(ctx), ['002-metti'])
  assert.ok(existsSync(join(fatti, '001-foto.json')))
  assert.equal(JSON.parse(readFileSync(join(uscita, '001-foto.esito.json'), 'utf8')).valore, 1)
})

test('comandi rotti diventano errori BS-0013, non fermano la porta', () => {
  const ctx = nuovo(); P.preparaPorta(ctx); const { entrata } = P.cartelle(ctx)
  writeFileSync(join(entrata, 'a.json'), '{rotto'); writeFileSync(join(entrata, 'b.json'), JSON.stringify({ dati: {} })); writeFileSync(join(entrata, 'c.json'), JSON.stringify({ comando: 'x.y', dati: [1] }))
  for (const n of ['a', 'b', 'c']) assert.equal(codiceErrore(() => P.leggiComando(ctx, n)), 'BS-0013')
  assert.equal(codiceErrore(() => P.leggiComando(ctx, '../fuori')), 'BS-0013')
})

/** Un cassetto di script finto con uno script Python vero che scrive un file nella cartella del lancio. */
function cassetto () {
  const c = mkdtempSync(join(tmpdir(), 'scultura-script-'))
  writeFileSync(join(c, 'eco.py'), 'import sys, os\nopen(os.path.join(os.environ["BANCO_LAVORO"], "eco.txt"), "w").write(" ".join(sys.argv[1:]))\nprint("fatto")\n')
  writeFileSync(join(c, 'script.json'), JSON.stringify({ script: [{ nome: 'eco', motore: 'python', file: 'eco.py', argomenti: ['a', 'b'], descrizione: 'prova' }] }))
  return c
}
const python = (() => { for (const p of ['/usr/bin/python3', '/usr/local/bin/python3']) if (existsSync(p)) return p; try { return execFileSync('which', ['python3']).toString().trim() } catch { return '' } })()

test('il cassetto: elenco, script sconosciuto, programma mancante, script fuori cartella', () => {
  const ctx = nuovo(), c = cassetto()
  assert.deepEqual(S.elenco([c]).map((s) => s.nome), ['eco'])
  assert.equal(codiceErrore(() => S.prepara(ctx, [c], { python }, 'rm', {})), 'BS-0014')
  assert.equal(codiceErrore(() => S.prepara(ctx, [c], {}, 'eco', {})), 'BS-0015')
  const d = mkdtempSync(join(tmpdir(), 'scultura-script-')); mkdirSync(join(d, 'x'))
  writeFileSync(join(d, 'script.json'), JSON.stringify({ script: [{ nome: 'fuori', motore: 'python', file: '../eco.py', argomenti: [] }] }))
  assert.equal(codiceErrore(() => S.elenco([d])), 'BS-0014')
})

test('uno script si lancia nella sua cartella di lavoro, con gli argomenti per nome e {lavoro}', { skip: !python && 'manca python3' }, async () => {
  const ctx = nuovo(), c = cassetto()
  const l = await S.lancia(ctx, [c], { python }, 'eco', { a: 'ciao', b: '{lavoro}/x.npz' })
  assert.equal(l.codice, 'LAV-0001'); assert.equal(l.uscita, 0); assert.deepEqual(l.file, ['eco.txt'])
  assert.equal(readFileSync(join(l.cartella, 'eco.txt'), 'utf8'), `ciao ${l.cartella}/x.npz`)
  assert.match(l.coda ?? '', /fatto/)
  assert.equal((await S.lancia(ctx, [c], { python }, 'eco', {})).codice, 'LAV-0002')
})

test('il cassetto del banco è descritto bene', () => {
  const s = S.elenco([new URL('../script', import.meta.url).pathname])
  assert.ok(s.length >= 5); for (const x of s) assert.ok(existsSync(join(x.cartella, x.file)), x.file)
})

test('ogni azione del banco si può chiamare dalla finestra (nessuno spazio di nomi dimenticato)', async () => {
  const { AZIONI, SPAZI_PAGINA } = await import('../src/laboratorio/azioni.ts')
  const fuori = Object.keys(AZIONI).filter((n) => !SPAZI_PAGINA.test(n))
  assert.deepEqual(fuori, [], 'azioni che la finestra non potrebbe chiamare')
})
