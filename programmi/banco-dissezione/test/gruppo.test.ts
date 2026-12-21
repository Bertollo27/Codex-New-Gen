// Prove delle proposte sul gruppo (lavoro gruppo/1, specifica 024): lavoro scritto con gruppo.bin e info.json, proposta
// controllata, riconoscitore spento che non blocca, errori; i gruppi tengono lavoro, proposta e tipo scelto.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { mkdtempSync, readFileSync, writeFileSync } from 'node:fs'
import { createServer } from 'node:http'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { contesto } from '../src/archivio/archivio.ts'
import { ErroreComune } from '../src/archivio/errori.ts'
import { incamera } from '../src/archivio/libreria.ts'
import { byteInTesto, impacchetta } from '../src/colore/bitset.ts'
import { propostaGruppoValida } from '../src/colore/gruppo.ts'
import { zoneValide } from '../src/colore/zone.ts'
import { chiediGruppo, esitoGruppo } from '../src/riconoscitore/lavoro.ts'

const nuovo = () => {
  const ctx = contesto(mkdtempSync(join(tmpdir(), 'banco-dati-'))), dir = mkdtempSync(join(tmpdir(), 'origine-')), f = join(dir, 'orco.glb')
  writeFileSync(f, 'orco'); return { ctx, codice: incamera(ctx, f).fascicolo.codice, modello: f }
}
const buona = { formato: 'gruppo-proposta/1', nome: 'stivale sx', facce_gruppo: 2, viste: 8, tipi: [{ tipo: 'stivale', sicurezza: 0.75, punteggio: 0.41 }, { tipo: 'schiniere', sicurezza: 0.25, punteggio: 0.2 }], non_so: false, colori: [{ lab: [30, 10, 5], rgb: '#5A3A2B', quota: 0.8 }], programma: 'PRG-0009 0.6.0' }

test('il lavoro gruppo/1: gruppo.bin e info.json, poi la proposta controllata', async () => {
  const { ctx, codice, modello } = nuovo()
  let risponde: 'si' | 'errore' = 'si'
  const server = createServer((req, res) => {
    let corpo = ''; req.on('data', (c) => { corpo += c }); req.on('end', () => {
      const { cartella } = JSON.parse(corpo), info = JSON.parse(readFileSync(join(cartella, 'info.json'), 'utf8'))
      assert.deepEqual([info.tipo, info.formato, info.nfacce, info.nome], ['gruppo', 'gruppo/1', 4, 'stivale sx'])
      assert.deepEqual([...readFileSync(join(cartella, 'gruppo.bin'))], [1, 1, 0, 0])
      if (risponde === 'si') writeFileSync(join(cartella, `${info.chiave}.gruppo.json`), JSON.stringify(buona))
      writeFileSync(join(cartella, 'fatto.json'), JSON.stringify(risponde === 'si' ? { formato: 'gruppo-proposta/1' } : { errore: 'nessuna vista' }))
      res.writeHead(200).end('{"messo":true}')
    })
  })
  await new Promise<void>((ok) => server.listen(0, '127.0.0.1', ok))
  process.env.BANCO_RICONOSCITORE = `http://127.0.0.1:${(server.address() as { port: number }).port}`
  try {
    const r = await chiediGruppo(ctx, { codice, modello, nome: 'stivale sx', gruppo: byteInTesto(Uint8Array.from([1, 5, 0, 0])), nfacce: 4 })
    const e = esitoGruppo(ctx, { codice, lavoro: r.lavoro })
    assert.deepEqual(e.proposta?.tipi.map((t) => t.tipo), ['stivale', 'schiniere']); assert.equal(e.proposta?.colori[0].rgb, '#5a3a2b')
    risponde = 'errore'
    const r2 = await chiediGruppo(ctx, { codice, modello, nome: 'stivale sx', gruppo: byteInTesto(Uint8Array.from([1, 1, 0, 0])), nfacce: 4, adesso: Date.now() + 5 })
    assert.throws(() => esitoGruppo(ctx, { codice, lavoro: r2.lavoro }), (x) => x instanceof ErroreComune && x.codice === 'BD-0020')
  } finally { server.close() }
})

test('riconoscitore spento: il lavoro aspetta, l\'esito è «non ancora»; gruppi sbagliati si fermano', async () => {
  const { ctx, codice, modello } = nuovo()
  process.env.BANCO_RICONOSCITORE = 'http://127.0.0.1:9'
  const r = await chiediGruppo(ctx, { codice, modello, nome: 'elmo', gruppo: byteInTesto(Uint8Array.from([0, 1])), nfacce: 2 })
  assert.match(r.nota ?? '', /aspetta/); assert.deepEqual(esitoGruppo(ctx, { codice, lavoro: r.lavoro }), { proposta: null })
  await assert.rejects(chiediGruppo(ctx, { codice, modello, nome: 'elmo', gruppo: byteInTesto(new Uint8Array(2)), nfacce: 2 }), /vuoto/)
  await assert.rejects(chiediGruppo(ctx, { codice, modello, nome: 'elmo', gruppo: byteInTesto(new Uint8Array(3)), nfacce: 2 }), /3 triangoli/)
  assert.throws(() => esitoGruppo(ctx, { codice, lavoro: '../altro' }), /lavoro sconosciuto/)
})

test('proposte sbagliate si fermano; i gruppi tengono lavoro, proposta e tipo', () => {
  assert.throws(() => propostaGruppoValida({ ...buona, tipi: [{ tipo: 'Stivale!', sicurezza: 0.5 }] }), /tipi/)
  assert.throws(() => propostaGruppoValida({ ...buona, colori: [{ rgb: 'rosso', quota: 1 }] }), /colori/)
  const zone = [{ id: 'z-1', nome: 'scarpa', materiale: 'cuoio', passi: [], facce: impacchetta(Uint8Array.from([1, 0])) }]
  const z = zoneValide({ formato: 'zone-colore/1', triangoli: 2, zone, insiemi: [{ id: 'g-1', nome: 'stivale sx', pezzi: ['z-1'], lavoro: 'bd-abcdef-1797000000000', proposta: buona, tipo: 'stivale' }] })
  assert.deepEqual([z.insiemi![0].lavoro, z.insiemi![0].tipo, z.insiemi![0].proposta?.tipi.length], ['bd-abcdef-1797000000000', 'stivale', 2])
  assert.throws(() => zoneValide({ formato: 'zone-colore/1', triangoli: 2, zone, insiemi: [{ id: 'g-1', nome: 'a', pezzi: ['z-1'], tipo: 'Elmo!' }] }), /tipo non valido/)
})
