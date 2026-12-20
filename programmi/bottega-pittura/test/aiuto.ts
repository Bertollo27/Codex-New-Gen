// Aiuti delle prove: pacchetti di stile finti, fatti su cartelle temporanee vere.
import assert from 'node:assert/strict'
import { mkdirSync, mkdtempSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import type { Contesto } from '../src/catalogo/catalogo.ts'
import { ErroreBottega } from '../src/catalogo/errori.ts'

export const cartella = (p: string) => mkdtempSync(join(tmpdir(), p))
export const nuovo = (): Contesto => ({ dati: cartella('bottega-dati-'), adesso: () => '2026-12-20T22:00:00' })
export const codiceErrore = (f: () => unknown) => { try { f() } catch (e) { assert.ok(e instanceof ErroreBottega, String(e)); return e.codice } assert.fail('nessun errore') }

/** Uno stile come la fine line old style del 20/12: tre blocchi, i valori di Nico come profilo predefinito. */
export function stileFinto (cambia: (s: Record<string, unknown>) => void = () => {}, dove = cartella('pacchetto-')): string {
  const s: Record<string, unknown> = {
    formato: 'bottega-stile/1', codice: 'STL-0002', nome: 'Fine line old style + pennarello', versione: 1,
    decisione: { chi: 'Nico', quando: '2026-12-20T07:12', frase: 'questa è la ricetta giusta' },
    produce: 'texture', ricetta: { comando: ['python', 'stile_texture.py', '{modello}', '{uscita}'], file: ['ricetta/stile_texture.py'] },
    blocchi: [
      { codice: 'colore', nome: 'Colore', voci: [{ codice: 'colore', nome: 'Colore', base: 1, min: 0, max: 1, passo: 0.05 }, { codice: 'locale', nome: 'Colore locale', base: 0.5, min: 0, max: 1, passo: 0.05 }] },
      { codice: 'ombre', nome: 'Ombre vive', voci: [{ codice: 'ombre', nome: 'Ombre vive', base: 1, min: 0, max: 1, passo: 0.05 }, { codice: 'nero', nome: 'Soglia nero', base: 0.3, min: 0, max: 1, passo: 0.05, spento: 1 }] },
    ],
    profili: { 'Valori di Nico 20/12': { colore: { locale: 0.25 }, ombre: { ombre: 0.7, nero: 0.2 } } },
    profilo_iniziale: 'Valori di Nico 20/12',
    esempi: ['esempi/bryvora.jpg'], requisiti: { testo: 'UV pulita', minuti: 10 },
  }
  cambia(s)
  mkdirSync(join(dove, 'ricetta'), { recursive: true }); mkdirSync(join(dove, 'esempi'), { recursive: true })
  writeFileSync(join(dove, 'ricetta', 'stile_texture.py'), 'print("congelato")')
  writeFileSync(join(dove, 'esempi', 'bryvora.jpg'), 'jpg')
  writeFileSync(join(dove, 'stile.json'), JSON.stringify(s))
  return dove
}
