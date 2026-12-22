// Prove della scansione a pezzi dal riconoscitore (lavoro scansione/1, specifica 020): lavoro scritto con info.json,
// risposta salvata come voce «pezzi_proposta», riconoscitore spento che non blocca, errori e lunghezze sbagliate.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { mkdtempSync, readFileSync, readdirSync, writeFileSync } from 'node:fs'
import { createServer, type Server } from 'node:http'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { catena, leggiVoce, salva } from '../../comune/src/fascicolo.ts'
import { contesto } from '../src/archivio/archivio.ts'
import { ErroreComune } from '../src/archivio/errori.ts'
import { incamera } from '../src/archivio/libreria.ts'
import { byteInTesto } from '../src/colore/bitset.ts'
import { ATTESA_SCANSIONE, cartellaScansioni, scansione, scheletroPerScansione } from '../src/riconoscitore/lavoro.ts'

const nuovo = () => {
  const ctx = contesto(mkdtempSync(join(tmpdir(), 'banco-dati-'))), dir = mkdtempSync(join(tmpdir(), 'origine-')), f = join(dir, 'orco.glb')
  writeFileSync(f, 'orco'); return { ctx, codice: incamera(ctx, f).fascicolo.codice }
}
const proposta = (facce: number) => ({ formato: 'pezzi-proposta/1', tipi: ['pelle', 'stivale'], zone: ['busto', 'gambe'], facce, lab: byteInTesto(new Uint8Array(facce).fill(1)), sicurezza: byteInTesto(new Uint8Array(facce).fill(80)), zona: byteInTesto(new Uint8Array(facce).fill(1)) })
const errore = (codice: string) => (e: unknown) => e instanceof ErroreComune && e.codice === codice

/** Riconoscitore finto: annota i lavori; «risponde» scrive la proposta (o l'errore) e fatto.json per ultimo. */
async function finto (risponde: 'no' | 'si' | 'errore' | 'corta'): Promise<{ server: Server; lavori: string[] }> {
  const lavori: string[] = []
  const server = createServer((req, res) => {
    let corpo = ''; req.on('data', (c) => { corpo += c }); req.on('end', () => {
      const { cartella } = JSON.parse(corpo); lavori.push(cartella)
      const info = JSON.parse(readFileSync(join(cartella, 'info.json'), 'utf8'))
      if (risponde === 'errore') writeFileSync(join(cartella, 'fatto.json'), JSON.stringify({ errore: 'glb compresso Draco' }))
      else if (risponde !== 'no') {
        writeFileSync(join(cartella, `${info.chiave}.pezzi_proposta.json`), JSON.stringify(proposta(risponde === 'corta' ? info.nfacce - 1 : info.nfacce)))
        writeFileSync(join(cartella, 'fatto.json'), JSON.stringify({ formato: 'pezzi-proposta/1', chiave: info.chiave, facce: info.nfacce }))
      }
      res.writeHead(200).end('{"messo":true}')
    })
  })
  await new Promise<void>((ok) => server.listen(0, '127.0.0.1', ok))
  process.env.BANCO_RICONOSCITORE = `http://127.0.0.1:${(server.address() as { port: number }).port}`
  return { server, lavori }
}

test('giro completo: lavoro scansione/1 scritto e chiesto, la proposta entra nella voce «pezzi_proposta», poi basta', async () => {
  const { ctx, codice } = nuovo(), { server, lavori } = await finto('si')
  try {
    const r = await scansione(ctx, { codice, modello: 'C:\\libreria\\orco.glb', nfacce: 12, avvia: true })
    assert.equal(r.stato, 'in corso'); assert.equal(lavori.length, 1)
    assert.deepEqual(JSON.parse(readFileSync(join(lavori[0], 'info.json'), 'utf8')), { tipo: 'scansione', formato: 'scansione/1', chiave: codice, modello: 'C:\\libreria\\orco.glb', nfacce: 12 })
    const f = await scansione(ctx, { codice, modello: 'x', nfacce: 12, avvia: false })
    assert.equal(f.stato, 'fatto'); assert.equal(catena(ctx, codice).find((s) => s.voce === 'pezzi_proposta')?.stato, 'fatto')
    assert.equal((leggiVoce(ctx, { codice, voce: 'pezzi_proposta' }).dati as { facce: number }).facce, 12)
    assert.equal((await scansione(ctx, { codice, modello: 'x', nfacce: 12, avvia: false })).stato, 'fatto'); assert.equal(lavori.length, 1)
  } finally { server.close() }
})

test('riconoscitore spento: il lavoro aspetta nella cartella, non se ne chiede un altro per 30 minuti', async () => {
  const { ctx, codice } = nuovo()
  process.env.BANCO_RICONOSCITORE = 'http://127.0.0.1:9'
  const t0 = 1_800_000_000_000
  const r = await scansione(ctx, { codice, modello: 'x', nfacce: 5, avvia: true, adesso: t0 })
  assert.equal(r.stato, 'in corso'); assert.match(r.nota ?? '', /aspetta che si accenda/)
  assert.equal((await scansione(ctx, { codice, modello: 'x', nfacce: 5, avvia: true, adesso: t0 + 60_000 })).stato, 'in corso')
  assert.equal(readdirSync(cartellaScansioni(ctx, codice)).length, 1)
  assert.equal((await scansione(ctx, { codice, modello: 'x', nfacce: 5, avvia: false, adesso: t0 + ATTESA_SCANSIONE + 1 })).stato, 'ferma')
  await scansione(ctx, { codice, modello: 'x', nfacce: 5, avvia: true, adesso: t0 + ATTESA_SCANSIONE + 1 })
  assert.equal(readdirSync(cartellaScansioni(ctx, codice)).length, 2)
})

test('errore del riconoscitore: la scansione si ferma col suo testo; proposta di lunghezza sbagliata: BD-0019', async () => {
  const a = nuovo(), s1 = await finto('errore')
  try {
    await scansione(a.ctx, { codice: a.codice, modello: 'x', nfacce: 4, avvia: true })
    const r = await scansione(a.ctx, { codice: a.codice, modello: 'x', nfacce: 4, avvia: false })
    assert.equal(r.stato, 'ferma'); assert.match(r.nota ?? '', /Draco/)
  } finally { s1.server.close() }
  const b = nuovo(), s2 = await finto('corta')
  try {
    await scansione(b.ctx, { codice: b.codice, modello: 'x', nfacce: 4, avvia: true })
    await assert.rejects(scansione(b.ctx, { codice: b.codice, modello: 'x', nfacce: 4, avvia: false }), errore('BD-0019'))
    assert.equal(catena(b.ctx, b.codice).find((s) => s.voce === 'pezzi_proposta')?.stato, 'manca')
  } finally { s2.server.close() }
  await assert.rejects(scansione(b.ctx, { codice: b.codice, modello: 'x', nfacce: 0, avvia: true }), errore('BC-0001'))
})

test('lo scheletro del fascicolo va nel lavoro (campo «scheletro», spazio «banco»); senza scheletro niente campo', async () => {
  const { ctx, codice } = nuovo()
  assert.deepEqual(scheletroPerScansione(ctx, codice), {})
  salva(ctx, { codice, voce: 'scheletro_foto', versione: '1', parametri: {}, dati: { base: 0, viste: [], punti: {} } })
  salva(ctx, { codice, voce: 'scheletro', versione: '1', parametri: {}, dati: { punti: { naso: { xyz: [0.012345678, 1.7, 0.1], orig: [0, 0, 0], ritoccato: true, viste: [] }, rotto: { xyz: [1, null, 2] } } } })
  const { server, lavori } = await finto('no')
  try {
    await scansione(ctx, { codice, modello: 'x', nfacce: 3, avvia: true })
    const info = JSON.parse(readFileSync(join(lavori[0], 'info.json'), 'utf8'))
    assert.deepEqual(info.scheletro, { spazio: 'banco', punti: { naso: [0.01235, 1.7, 0.1] } })
  } finally { server.close() }
})
