// LA LINGUA DEI CANTIERI (Nico 16/12/2026, docs/cantieri.md): eventi del nucleo, porta unica dei moduli, elenco unico
// dei prefissi dei codici fissi e manifesti modulo.json.
import { test, after } from 'node:test'
import assert from 'node:assert/strict'
import { existsSync, mkdtempSync, readFileSync, readdirSync, rmSync, statSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { dirname, join, relative, resolve, sep } from 'node:path'
import { annuncia, ascolta, chiama, dichiaraEvento } from '../server/porta.ts'
import { eventi } from '../server/nucleo/eventi.ts'
import { chiudiCampagne } from '../server/db/campagna.ts'
import { TIPI_ENTITA } from '../server/nucleo/codici.ts'
import { LIBRERIE } from '../server/librerie/anagrafe.ts'

const RADICE = join(import.meta.dirname, '..')
const tutti = (d: string): string[] => readdirSync(d).flatMap((n) => { const p = join(d, n); return statSync(p).isDirectory() ? (n === 'node_modules' || n === 'dist' ? [] : tutti(p)) : /\.ts$/.test(n) ? [p] : [] })
const prefissi: { prefisso: string; di: string; cosa: string }[] = JSON.parse(readFileSync(join(RADICE, 'condiviso', 'prefissi.json'), 'utf8')).prefissi
const MODULI = readdirSync(join(RADICE, 'moduli')).filter((n) => statSync(join(RADICE, 'moduli', n)).isDirectory())
const radice = mkdtempSync(join(tmpdir(), 'ng-cantieri-'))
after(() => { chiudiCampagne(); rmSync(radice, { recursive: true, force: true }) })

test('eventi: si dichiarano, si ascoltano, portano solo valori semplici, un ascoltatore che sbaglia non ferma gli altri', () => {
  dichiaraEvento('prova.campana.suonata', 'prova')
  assert.throws(() => dichiaraEvento('prova.campana.suonata', 'di nuovo'), /già dichiarato/)
  assert.throws(() => dichiaraEvento('campana', 'x'), /non valido/)
  assert.throws(() => annuncia('prova.mai.dichiarato', {}), /non dichiarato/)
  const sentiti: unknown[] = []
  ascolta('prova.campana.suonata', 'rotto', () => { throw new Error('guasto') })
  ascolta('prova.campana.suonata', 'buono', (d) => { (d as { colpi: number[] }).colpi.push(9); sentiti.push(d) })
  assert.throws(() => ascolta('prova.campana.suonata', 'buono', () => {}), /ascolta già/)
  const dati = { colpi: [1, 2], luogo: 'luogo-AB12', forte: true }
  assert.deepEqual(annuncia('prova.campana.suonata', dati), [{ chi: 'rotto', errore: 'guasto' }])
  assert.deepEqual(sentiti, [{ colpi: [1, 2, 9], luogo: 'luogo-AB12', forte: true }])
  assert.deepEqual(dati.colpi, [1, 2], 'chi ascolta riceve una copia')
  assert.throws(() => annuncia('prova.campana.suonata', { quando: new Date() }), /valori semplici/)
  assert.ok(eventi().some((e) => e.nome === 'tempo.stagione.cambiata'))
})

test('il motore del tempo annuncia il cambio di stagione, anche con la Mano del master', async () => {
  const visti: { chi: string[]; da: string; a: string }[] = []
  ascolta('tempo.stagione.cambiata', 'prova-cantieri', (d) => visti.push(d as typeof visti[number]))
  const c = { campagna: 'stagioni' }
  await chiama({ dati: radice }, 'tempo.scorri', { ...c, minuti: 60 })
  assert.equal(visti.length, 0, 'un\'ora non cambia stagione')
  await chiama({ dati: radice }, 'tempo.scorri', { ...c, fino: { mese: 3, giorno: 1, fase: 'mattina' }, genere: 'viaggio' })
  assert.deepEqual(visti.map((v) => [v.chi, v.da, v.a]), [[[], 'inverno', 'primavera']])
  await chiama({ dati: radice }, 'tempo.imposta', { ...c, data: { mese: 1, giorno: 1 } })
  assert.deepEqual(visti.at(-1)!.a, 'inverno')
})

test('ogni prefisso ha un solo padrone, il core o un modulo che esiste', () => {
  const visti = new Set<string>()
  for (const p of prefissi) {
    assert.match(p.prefisso, /^[a-z][a-z0-9]*$/, p.prefisso)
    assert.ok(!visti.has(p.prefisso), `prefisso ripetuto: ${p.prefisso}`)
    visti.add(p.prefisso)
    assert.ok(p.di === 'core' || MODULI.includes(p.di), `${p.prefisso}: padrone sconosciuto ${p.di}`)
    assert.ok(p.cosa.trim(), `${p.prefisso}: cosa`)
  }
})

test('il core usa solo prefissi suoi', () => {
  const delCore = new Set(prefissi.filter((p) => p.di === 'core').map((p) => p.prefisso))
  const usati = new Set<string>([...TIPI_ENTITA, ...Object.values(LIBRERIE).map((l) => l.prefisso), 'gi'])
  for (const f of tutti(join(RADICE, 'server'))) {
    for (const m of readFileSync(f, 'utf8').matchAll(/\b(?:nuovoCodice|codice)\('([a-z][a-z0-9]*)'/g)) usati.add(m[1])
  }
  for (const u of usati) assert.ok(delCore.has(u), `il core usa il prefisso ${u}, che non è suo in condiviso/prefissi.json`)
})

test('i moduli entrano nel core solo dalla porta e dai tipi di condiviso/ (eccezioni da togliere in test/porta-eccezioni.json)', () => {
  const eccezioni: Record<string, string[]> = JSON.parse(readFileSync(join(RADICE, 'test', 'porta-eccezioni.json'), 'utf8')).eccezioni
  const trovate: Record<string, string[]> = {}
  for (const nome of MODULI) {
    const cartella = join(RADICE, 'moduli', nome)
    for (const f of tutti(cartella)) {
      for (const m of readFileSync(f, 'utf8').matchAll(/(?:from|import)\s+['"](\.[^'"]+)['"]/g)) {
        const dove = resolve(dirname(f), m[1])
        if (dove.startsWith(cartella + sep)) continue
        const r = relative(RADICE, dove).split(sep).join('/')
        if (r === 'server/porta.ts' || r.startsWith('condiviso/')) continue
        const chi = relative(RADICE, f).split(sep).join('/')
        ;(trovate[chi] ??= []).push(r)
      }
    }
  }
  for (const k of Object.keys(trovate)) trovate[k].sort()
  const attese = Object.fromEntries(Object.entries(eccezioni).map(([k, v]) => [k, [...v].sort()]))
  assert.deepEqual(trovate, attese, 'un modulo prende dal core qualcosa che non è la porta; se hai tolto un\'eccezione, toglila anche dal file')
})

test('i manifesti modulo.json hanno i campi del formato e prefissi loro', () => {
  const STATI = ['idea', 'demo', 'approvato', 'sviluppo', 'collaudo', 'collegato']
  for (const nome of MODULI) {
    const file = join(RADICE, 'moduli', nome, 'modulo.json')
    if (!existsSync(file)) continue
    const m = JSON.parse(readFileSync(file, 'utf8'))
    assert.equal(m.nome, nome)
    assert.match(m.prefisso, /^[a-z][a-z0-9]*$/, `${nome}: prefisso`)
    assert.ok(STATI.includes(m.stato), `${nome}: stato`)
    assert.ok(Number.isInteger(m.versione_lingua) && m.versione_lingua >= 1, `${nome}: versione_lingua`)
    for (const a of [...m.offre.azioni, ...m.offre.eventi]) assert.ok(String(a).startsWith(`${m.prefisso}.`), `${nome}: ${a} non ha il suo prefisso`)
    for (const c of m.offre.codici) assert.ok(prefissi.some((p) => p.prefisso === c && p.di === nome), `${nome}: il codice ${c} non è suo in condiviso/prefissi.json`)
    for (const k of ['azioni', 'eventi', 'moduli']) assert.ok(Array.isArray(m.usa[k]), `${nome}: usa.${k}`)
    assert.ok(Array.isArray(m.chiede) && Array.isArray(m.programmi), `${nome}: chiede e programmi`)
  }
})
