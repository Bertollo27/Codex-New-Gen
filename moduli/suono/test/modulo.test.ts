// Prove del modulo Suono: le pagine mostrano e mandano azioni (regola di NG) e il back improvvisa davvero.
// Eccezioni dichiarate: opensheetmusicdisplay disegna la partitura (come nella pagina Orchestra); la pagina usa il MOTORE DI RESA audio dell'esecutore (cantieri/direttore/esecutore/web.ts),
// come la pagina del Mondo 3D usa Three.js per disegnare; le scelte musicali stanno tutte nel back.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readdirSync, readFileSync, mkdirSync, writeFileSync, mkdtempSync } from 'node:fs'
import { join } from 'node:path'
import { tmpdir } from 'node:os'
import { catalogo, esegui } from '../server/azioni.ts'
import { Improvvisatore, MOOD, LIBRERIA_BRANI, STRUMENTO } from '../cantieri/compositore/improvvisatore/improvvisatore.ts'

const PAGINE = join(import.meta.dirname, '..', 'client', 'src')
const file = readdirSync(PAGINE).filter((n) => /\.(ts|tsx)$/.test(n))
const AMMESSE = new Set(['react', 'react-dom/client', 'opensheetmusicdisplay', '../../cantieri/direttore/esecutore/web.ts'])

test('le pagine importano solo pagine, React e il motore di resa', () => {
  const sbagli: string[] = []
  for (const n of file) for (const m of readFileSync(join(PAGINE, n), 'utf8').matchAll(/^\s*import\s+(type\s+)?[^'"]*?from\s+['"]([^'"]+)['"]|^\s*import\s+['"]([^'"]+)['"]/gm)) {
    const da = m[2] ?? m[3]
    if (da.startsWith('./') || AMMESSE.has(da)) continue
    sbagli.push(`${n}: ${da}`)
  }
  assert.deepEqual(sbagli, [])
})

test('si parla col back solo da server.ts; ogni azione chiamata esiste', () => {
  assert.deepEqual(file.filter((n) => n !== 'server.ts' && /\bfetch\s*\(|XMLHttpRequest|WebSocket/.test(readFileSync(join(PAGINE, n), 'utf8'))), [])
  const vere = new Set(catalogo().map((a) => a.nome))
  const chiamate = file.flatMap((n) => [...readFileSync(join(PAGINE, n), 'utf8').matchAll(/'(suono(?:\.[a-z]+)+)'/g)].map((m) => m[1]))
  assert.ok(chiamate.length >= 3)
  assert.deepEqual(chiamate.filter((c) => !vere.has(c)), [])
})

test('ogni strumento dei brani ha un posto nella libreria e ogni mood un brano', () => {
  for (const b of LIBRERIA_BRANI) for (const l of b.strati) {
    assert.ok(STRUMENTO[l.str], `${b.id}: ${l.str}`)
    for (const v of Object.keys(l.voci ?? {})) assert.ok(STRUMENTO[v], `${b.id}: ${v}`)
  }
  for (const m of Object.values(MOOD)) assert.ok(LIBRERIA_BRANI.some((b) => b.id === m.brano), m.brano)
})

// capacità finte larghe: ogni strumento suona da 24 a 108, le percussioni hanno un colpo
const cap = Object.fromEntries([...new Set(Object.values(STRUMENTO))].map((s) => [s, ['tamburo-a-cornice', 'tamburello', 'darbuka', 'rullante', 'gran-cassa', 'piatti', 'gong', 'triangolo', 'legni', 'timpani'].includes(s)
  ? { basso: 36, alto: 60, tipo: 'colpi' as const, colpi: s === 'timpani' ? { colpo: { note: [40, 43, 45, 47, 50] } } : { colpo: { tasto: 36 } } }
  : { basso: 24, alto: 108, tipo: 'tenuto' as const }]))

test("l'improvvisatore scrive battute piene, nel tempo, e il mood cambia brano a inizio sezione", () => {
  const imp = new Improvvisatore(cap, 3)
  imp.imposta('allegro')
  let cambio = -1
  for (let i = 0; i < 40; i++) {
    if (i === 10) imp.imposta('cupo')
    const b = imp.battuta()
    assert.ok(b.durata > 0.5 && b.durata < 6)
    for (const n of b.note) { assert.ok(n.t >= -0.01 && n.t < b.durata + 0.05, `nota fuori battuta ${n.t}`); assert.ok(n.vel >= 1 && n.vel <= 127); assert.ok(Number.isInteger(n.midi)) }
    if (b.brano === 'cripta' && cambio < 0) { cambio = i; assert.equal(b.indice, 0) }
    if (i < 10) assert.equal(b.brano, 'taverna')
  }
  assert.ok(cambio >= 10, 'il cupo non è mai arrivato')
})

test('la tensione accende gli strati: più tensione, più strumenti', () => {
  const conta = (t: number) => { const imp = new Improvvisatore(cap, 9); imp.imposta('teso', t); const s = new Set<string>(); for (let i = 0; i < 16; i++) imp.battuta().note.forEach((n) => s.add(n.strato)); return s.size }
  assert.ok(conta(95) > conta(5))
})

test('il back legge la libreria dalla cartella e improvvisa per la pagina', async () => {
  const dati = mkdtempSync(join(tmpdir(), 'suono-')), lib = join(dati, 'suono', 'libreria-sfz', 'violino')
  mkdirSync(lib, { recursive: true })
  writeFileSync(join(lib, 'violino.sfz'), '// Violino — prova\n<control> default_path=campioni/\n<group> lovel=1 hivel=127\n<region> sample=mf_69.flac pitch_keycenter=69 lokey=55 hikey=100 tune=0 volume=0 loop_mode=loop_continuous loop_start=100 loop_end=2000\n')
  writeFileSync(join(lib, 'violino.json'), JSON.stringify({ nome: 'violino', titolo: 'Violino', tipo: 'tenuto', sr: 44100, credito: 'prova', note: {} }))
  delete process.env.SUONO_LIBRERIA
  const ctx = { dati }
  const voci = await esegui(ctx, 'suono.vivo.strumenti', {}) as { nome: string }[]
  assert.deepEqual(voci.map((v) => v.nome), ['violino'])
  await esegui(ctx, 'suono.vivo.imposta', { mood: 'nobile', tensione: 60 })
  const r = await esegui(ctx, 'suono.vivo.battute', { quante: 4 }) as { battute: { note: { strumento: string }[] }[]; strumenti: string[] }
  assert.equal(r.battute.length, 4)
  assert.ok(r.battute.every((b) => b.note.every((n) => n.strumento === 'violino')))
})
