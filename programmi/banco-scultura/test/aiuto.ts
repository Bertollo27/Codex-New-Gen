// Aiuti delle prove: cartelle temporanee vere e la lettura del codice d'errore.
import assert from 'node:assert/strict'
import { mkdtempSync, readFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import type { Ricetta } from '../src/forme/ricetta.ts'
import type { Contesto } from '../src/laboratorio/archivio.ts'
import { ErroreComune } from '../src/laboratorio/errori.ts'

export const nuovo = (): Contesto => ({ dati: mkdtempSync(join(tmpdir(), 'scultura-dati-')), adesso: () => '2026-12-21T07:30:00' })
export const busto = (): Ricetta => JSON.parse(readFileSync(new URL('../esempi/busto.json', import.meta.url), 'utf8')) as Ricetta
export const codiceErrore = (f: () => unknown) => { try { f() } catch (e) { assert.ok(e instanceof ErroreComune, String(e)); return e.codice } assert.fail('nessun errore') }
export const codiceErroreA = async (f: () => Promise<unknown>) => { try { await f() } catch (e) { assert.ok(e instanceof ErroreComune, String(e)); return e.codice } assert.fail('nessun errore') }
