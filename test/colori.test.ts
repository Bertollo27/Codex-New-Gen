// LO STILE ARRIVA DA SOLO (Nico 17/12/2026, docs/schede/temi.md): le pagine non scrivono colori a mano, prendono la
// pelle dai token del tema (--t-…) e dell'ambiente (--a-…). Così ogni pagina nuova segue da sola tema, bordo
// d'ambiente e Leggero. I colori dei temi vivono solo in client/src/kit/; le simulazioni sono dati.
// Eccezioni ammesse: un colore che è un SIGNIFICATO (stato, il viola dell'IA) o il CONTENUTO DI UNA SCENA (carta
// della mappa, pianta del Luogo), segnati sulla stessa riga con un commento che dice «significato» o «scena».
// Le pagine scritte prima hanno il loro debito in test/colori-debito.json: per file può solo scendere.

import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readdirSync, readFileSync, statSync } from 'node:fs'
import { join, relative, sep } from 'node:path'

const RADICE = join(import.meta.dirname, '..', 'client', 'src')
const FUORI = [join(RADICE, 'kit') + sep, join(RADICE, 'simulazioni') + sep]
const DEBITO: Record<string, number> = JSON.parse(readFileSync(join(import.meta.dirname, 'colori-debito.json'), 'utf8')).file

function file(d: string): string[] {
  return readdirSync(d).flatMap((n) => { const p = join(d, n); return statSync(p).isDirectory() ? file(p) : /\.(tsx?|css)$/.test(n) ? [p] : [] })
}
/** I colori scritti a mano in un file, tolte le righe segnate come significato o scena. */
export const colori = (testo: string) => testo.split('\n').filter((r) => !/\/[*/].*\b(significato|scena)\b/i.test(r))
  .reduce((n, r) => n + (r.match(/#[0-9a-fA-F]{3,8}\b/g)?.length ?? 0), 0)

test('le pagine non aggiungono colori scritti a mano: usano i token del tema e dell\'ambiente', () => {
  const sbagli: string[] = []
  for (const f of file(RADICE).filter((f) => !FUORI.some((d) => f.startsWith(d)))) {
    const dove = relative(RADICE, f).split(sep).join('/')
    const n = colori(readFileSync(f, 'utf8')), max = DEBITO[dove] ?? 0
    if (n > max) sbagli.push(`${dove}: ${n} colori scritti a mano (al massimo ${max}); usa i token --t-… / --a-… o segna «significato» / «scena»`)
  }
  assert.deepEqual(sbagli, [])
})

test('il conto dei colori vede i colori e salta le righe segnate', () => {
  assert.equal(colori('a { color: #fff; background: #2a2620; }'), 2)
  assert.equal(colori('.ok { color: #2f7d4f; } /* significato: fatto */\n.mappa { fill: #d9d3c2; } /* scena */'), 0)
  assert.equal(colori('a { color: var(--t-inchiostro); }'), 0)
})
