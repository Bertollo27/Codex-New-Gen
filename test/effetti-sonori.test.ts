// La filiera degli effetti sonori (RV8): un suono trovato con la ricerca entra dai 5 passi, con l'analizzatore vero.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { mkdtempSync, readFileSync, existsSync, rmSync } from 'node:fs'
import { join } from 'node:path'
import { tmpdir } from 'node:os'
import { execFileSync } from 'node:child_process'
import { esegui } from '../server/azioni/indice.ts'
import { chiudiLibrerie } from '../server/librerie/anagrafe.ts'
import type { Asset, RigaPasso } from '../condiviso/tipi.ts'

const ID = '0f4c1a2b-3c4d-4e5f-8a9b-0c1d2e3f4a5b'

test('un effetto sonoro passa dalla filiera: fonte coi sinonimi, analisi misurata, tag della lista chiusa, nome NG, revisione', async () => {
  const radice = mkdtempSync(join(tmpdir(), 'ng-effetti-'))
  // un secondo di suono vero (sinusoide a volume medio), fatto con ffmpeg
  const wav = join(radice, 'porta.wav')
  execFileSync('ffmpeg', ['-v', 'error', '-f', 'lavfi', '-i', 'sine=frequency=330:duration=1', '-af', 'volume=-14dB', '-ar', '44100', wav])
  const voce = { id: ID, title: 'Old wooden door creak.wav', creator: 'Mario', license: 'by', license_version: '4.0', foreign_landing_url: 'https://example.org/porta', url: 'https://example.org/porta.wav', tags: [{ name: 'door' }, { name: 'creak' }, { name: 'indoor' }], duration: 1000, sample_rate: 44100, filetype: 'wav' }
  const rete = (async (u: string | URL) => {
    const url = String(u)
    if (url === 'https://example.org/porta.wav') return new Response(readFileSync(wav))
    if (url.startsWith(`https://api.openverse.org/v1/audio/${ID}/`)) return Response.json(voce)
    return Response.json({ results: [voce] })
  }) as typeof fetch
  const ctx = { dati: join(radice, 'dati'), chiaveCassaforte: join(radice, 'fuori', 'chiave'), fetch: rete }
  const fai = async <T>(nome: string, x: unknown = null) => await esegui(ctx, nome, x) as T
  try {
    const c = await fai<{ codice: string }>('centralino.collega', { servizio: 'openverse' })
    const { asset: x, passi } = await fai<{ asset: Asset; passi: RigaPasso[] }>('effetto.archivia', { id: ID, connessione: c.codice })
    assert.deepEqual(passi.map((p) => p.passo), ['fonte', 'analisi', 'tag', 'nome', 'revisione'])
    // 1 fonte: le parole inglesi diventano tag della lista chiusa
    assert.ok(passi[0].righe.some((r) => r === 'tag «door» → porte'))
    // 2 analisi: misurata dal file (LUFS), non inventata
    assert.ok(passi[1].righe.some((r) => /LUFS/.test(r)), passi[1].righe.join(' | '))
    assert.ok(!passi[1].righe.some((r) => /non misurat/.test(r)))
    // 3 tag e 4 nome: categoria trovata dalla fonte, nome NG e codice fisso
    assert.ok(x.tag.includes('porte') && x.tag.includes('cigolio') && x.tag.includes('interno'))
    assert.equal(`${x.cartella}/${x.nome}.${x.estensione}`, 'effetti-sonori/porte/old-wooden-door-creak.wav')
    assert.match(x.codice, /^es-[0-9A-Z]{4}$/)
    assert.equal(x.revisione.stato, 'in revisione')
    assert.equal(x.credito?.licenza, 'CC BY 4.0')
    assert.ok(existsSync(join(ctx.dati, 'librerie', 'effetti-sonori', 'porte', 'old-wooden-door-creak.wav')))
    // i passi restano leggibili dopo, e lo stesso suono non entra due volte
    assert.deepEqual(await fai<RigaPasso[]>('asset.filiera', { codice: x.codice }), passi)
    await assert.rejects(() => fai('effetto.archivia', { id: ID, connessione: c.codice }), /già nella libreria/)
    await assert.rejects(() => fai('effetto.archivia', { id: ID, connessione: c.codice, categoria: 'astronavi' }), /già|Categoria/)
  } finally { chiudiLibrerie(); rmSync(radice, { recursive: true, force: true }) }
})

test('le note di valutazione: a tutto l\'asset o a un punto, in ordine, e si tolgono', async () => {
  const { librerie: apri, registra, commenta, togliCommento, chiudiLibrerie: chiudi } = await import('../server/librerie/anagrafe.ts')
  const radice = mkdtempSync(join(tmpdir(), 'ng-note-'))
  try {
    const l = apri(join(radice, 'dati'))
    const x = registra(l, { libreria: 'spartiti', nome: 'danze/saltarello', estensione: 'musicxml' })
    commenta(l, { codice: x.codice, testo: 'qui il flauto è troppo forte', secondi: 12.257 })
    commenta(l, { codice: x.codice, testo: 'attacco della seconda parte', battuta: 9 })
    let n = commenta(l, { codice: x.codice, testo: 'bello, ma lento' })
    assert.deepEqual(n.map((c) => [c.testo, c.secondi, c.battuta]), [['bello, ma lento', null, null], ['attacco della seconda parte', null, 9], ['qui il flauto è troppo forte', 12.26, null]])
    assert.throws(() => commenta(l, { codice: x.codice, testo: ' ' }), /Scrivi/)
    assert.throws(() => commenta(l, { codice: x.codice, testo: 'x', battuta: 0 }), /battuta/)
    n = togliCommento(l, { numero: n[0].numero })
    assert.equal(n.length, 2)
  } finally { chiudi(); rmSync(radice, { recursive: true, force: true }) }
})
