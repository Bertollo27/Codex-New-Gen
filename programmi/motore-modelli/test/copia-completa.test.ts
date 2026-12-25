// Motore dei modelli (programmi/motore-modelli, in prova): la copia nel repository deve bastare a sé stessa. Si lancia con: node --test programmi/motore-modelli/test/*.test.ts
// Nato dal 24/12/2026: sul portatile di Nico mancava dati-studi/ambienti (escluso da .gitignore) e la ricetta passata
// come file non si componeva. Qui: ogni file che le regole citano esiste ed è nel repository; la ricetta da file si compone.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { execFileSync, spawnSync } from 'node:child_process'
import { existsSync, mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join, relative } from 'node:path'

const RADICE = join(import.meta.dirname, '..', '..', '..')
const M = join(RADICE, 'programmi', 'motore-modelli')
const REG = join(M, 'regole')
const STUDI = join(M, 'dati-studi')
const json = (p: string): any => JSON.parse(readFileSync(p, 'utf8'))
const tracciati = new Set(execFileSync('git', ['ls-files', 'programmi/motore-modelli'], { cwd: RADICE, encoding: 'utf8' }).split('\n').filter(Boolean))
const nelRepo = (p: string): boolean => existsSync(p) && tracciati.has(relative(RADICE, p).split('\\').join('/'))

test('motore: le regole degli studi citate dai pezzi stanno in dati-studi e nel repository', () => {
  const fileStudio = join(STUDI, 'ambienti', 'E2231-muro', 'dati', 'regole-E2231.json')
  const citate = readdirSync(REG).filter((n) => n.endsWith('.json')).flatMap((n) => {
    const testo = readFileSync(join(REG, n), 'utf8'); return [...testo.matchAll(/"regola":\s*"(E2231-[^"]+)"/g)].map((x) => [n, x[1]!] as const)
  })
  if (!citate.length) return
  assert.ok(nelRepo(fileStudio), 'dati-studi/ambienti/E2231-muro/dati/regole-E2231.json manca o non è nel repository (.gitignore?)')
  const ids = new Set((json(fileStudio).regole as { id: string }[]).map((r) => r.id))
  for (const [n, id] of citate) assert.ok(ids.has(id), `regole/${n} cita ${id}, che non c'è in regole-E2231.json`)
})

test('motore: le cartelle di schede degli studi esistono in dati-studi', () => {
  for (const c of json(join(REG, 'schede', 'altre-cartelle.json')).cartelle as string[]) {
    const p = c.startsWith('/') ? c : join(STUDI, c)
    assert.ok(existsSync(p) && readdirSync(p).some((f) => nelRepo(join(p, f))), `manca ${c} in dati-studi`)
  }
})

test('motore: ogni anello, forma e script citato da catena e ricette è nel repository', () => {
  for (const a of json(join(REG, 'catena.json')).anelli as { id: string }[]) assert.ok(nelRepo(join(M, 'codice', 'anelli', `${a.id}.py`)), `anello ${a.id}`)
  for (const n of readdirSync(join(REG, 'ricette'))) {
    const r = json(join(REG, 'ricette', n))
    for (const f of (r.figli ?? [r]) as { pezzo?: string; script?: string; guscio?: boolean }[]) {
      if (f.guscio) { assert.ok(nelRepo(join(M, 'codice', f.script ?? 'stanza.py')), `${n}: ${f.script}`); assert.ok(nelRepo(join(REG, 'stanza.json')), `${n}: regole/stanza.json`); continue }
      if (!f.pezzo) continue
      assert.ok(nelRepo(join(M, 'codice', 'forme', `${f.pezzo}.py`)), `${n}: forma di ${f.pezzo}`)
      assert.ok(nelRepo(join(REG, `${f.pezzo}.json`)), `${n}: regole/${f.pezzo}.json`)
    }
  }
})

test('motore: una ricetta passata come file {"id":…} si compone con la ricetta di quel nome', (t) => {
  const py = ['python3', 'python'].find((c) => spawnSync(c, ['--version']).status === 0)
  if (!py) { t.skip('python non disponibile'); return }
  const d = mkdtempSync(join(tmpdir(), 'ng-motore-'))
  try {
    const f = join(d, 'ricetta.json'); writeFileSync(f, JSON.stringify({ id: 'angolo', seme: 2, lusso: 0.3 }))
    const r = spawnSync(py, ['-c', 'import sys, json; sys.path.insert(0, sys.argv[1]); from anelli.ricetta import carica; r = carica(sys.argv[2]); print(json.dumps({"figli": len(r.get("figli", [])), "seme": r["seme"], "lusso": r["lusso"]}))',
      join(M, 'codice'), f], { encoding: 'utf8' })
    assert.equal(r.status, 0, r.stderr)
    const esito = JSON.parse(r.stdout.trim().split('\n').pop()!)
    assert.ok(esito.figli > 0, 'la ricetta da file non ha i figli della ricetta «angolo»')
    assert.equal(esito.seme, 2); assert.equal(esito.lusso, 0.3)
  } finally { rmSync(d, { recursive: true, force: true }) }
})

test('motore: le schede delle variabili citate dai pezzi («variabili.file») stanno in dati-studi e nel repository', () => {
  for (const n of readdirSync(REG).filter((x) => x.endsWith('.json'))) {
    const v = json(join(REG, n)).variabili
    if (!v || typeof v.file !== 'string') continue
    assert.ok(nelRepo(join(STUDI, v.file)), `regole/${n} legge dati-studi/${v.file}, che manca o non è nel repository`)
  }
})

// Nato dal 25/12/2026: masso.py e recinzione.py leggevano i dati da /mnt/project-files (solo nel container) e sul PC
// non partivano. Un percorso del container nel codice va bene solo come ripiego (dopo una variabile o un controllo
// che esista), mai come unica fonte. varieta_sedie.py è uno strumento di studio, non parte del motore.
test('motore: nessun percorso del container come unica fonte nel codice', () => {
  const STUDIO = new Set(['varieta_sedie.py'])
  const cartelle = [join(M, 'codice'), join(M, 'codice', 'anelli'), join(M, 'codice', 'forme')].filter(existsSync)
  for (const c of cartelle) for (const n of readdirSync(c).filter((f) => f.endsWith('.py') && !STUDIO.has(f))) {
    const righe = readFileSync(join(c, n), 'utf8').split('\n')
    righe.forEach((r, i) => {
      const codice = r.split('#')[0]!
      if (!codice.includes('/mnt/project-files')) return
      const intorno = righe.slice(Math.max(0, i - 2), i + 1).join('\n')
      assert.ok(/exists|isdir|environ|RICERCA/.test(intorno), `${relative(M, join(c, n))}:${i + 1} usa /mnt/project-files senza ripiego`)
    })
  }
})
