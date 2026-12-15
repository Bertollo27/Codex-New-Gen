// L'archivio degli spartiti: letture dei file, licenze brano per brano, importatore, ricerca e archiviazione come asset.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { mkdtempSync, mkdirSync, writeFileSync, readFileSync, existsSync, rmSync } from 'node:fs'
import { join } from 'node:path'
import { tmpdir } from 'node:os'
import { execFileSync } from 'node:child_process'
import { esegui } from '../server/azioni/indice.ts'
import { leggiMidi, leggiMusicXml, leggiRdfMutopia, tonalita, type VoceSpartito } from '../server/centralino/spartiti.ts'
import { licenzaAmmessa } from '../server/centralino/licenze.ts'
import { chiudiLibrerie } from '../server/librerie/anagrafe.ts'
import type { Asset, EsitoRicerca } from '../condiviso/tipi.ts'

/** Un MIDI piccolissimo: intestazione e una traccia con metro 3/4 e tonalità Re minore (−1, minore). */
const midi = () => new Uint8Array([
  ...Buffer.from('MThd'), 0, 0, 0, 6, 0, 0, 0, 1, 0, 96, ...Buffer.from('MTrk'), 0, 0, 0, 19,
  0, 0xff, 0x58, 4, 3, 2, 24, 8, 0, 0xff, 0x59, 2, 0xff, 1, 0, 0xff, 0x2f, 0, 0,
])
const XML = '<?xml version="1.0"?><score-partwise><work><work-title>Pavana di prova</work-title></work><identification><creator type="composer">Anonimo</creator></identification><part><measure><attributes><key><fifths>2</fifths><mode>major</mode></key><time><beats>2</beats><beat-type>2</beat-type></time></attributes></measure></part></score-partwise>'
const RDF = (titolo: string, licenza: string, n: number) => `<rdf:RDF><rdf:Description rdf:about="."><mp:title>${titolo}</mp:title><mp:composer>Traditional</mp:composer><mp:style>Renaissance</mp:style><mp:licence>${licenza}</mp:licence><mp:midFile>brano${n}.mid</mp:midFile><mp:id>Mutopia-2010/01/01-${n}</mp:id></rdf:Description></rdf:RDF>`

test('metro e tonalità si leggono da MIDI e MusicXML, la scheda di Mutopia dà titolo, licenza e pagina', () => {
  assert.equal(tonalita(-3, false), 'Mib maggiore'); assert.equal(tonalita(3, true), 'Fa# minore'); assert.equal(tonalita(9, false), null)
  assert.deepEqual(leggiMidi(midi()), { metro: '3/4', tonalita: 'Re minore' })
  assert.deepEqual(leggiMidi(new Uint8Array([1, 2, 3])), { metro: null, tonalita: null })
  assert.deepEqual(leggiMusicXml(XML), { titolo: 'Pavana di prova', autore: 'Anonimo', metro: '2/2', tonalita: 'Re maggiore' })
  const m = leggiRdfMutopia(RDF('Branle', 'Public Domain', 42))
  assert.deepEqual([m.titolo, m.autore, m.stile, m.licenza, m.midi], ['Branle', 'Traditional', 'Renaissance', 'Public Domain', 'brano42.mid'])
  assert.equal(m.fonte, 'https://www.mutopiaproject.org/cgibin/piece-info.cgi?id=42')
})

test('le licenze scritte per esteso passano solo se sono CC0, pubblico dominio o CC BY 3.0/4.0', () => {
  assert.equal(licenzaAmmessa('Creative Commons Attribution 4.0'), 'CC BY 4.0')
  assert.equal(licenzaAmmessa('Creative Commons Attribution 3.0 Unported'), 'CC BY 3.0')
  assert.equal(licenzaAmmessa('CC BY 4.0'), 'CC BY 4.0')
  assert.equal(licenzaAmmessa('CC0 1.0 Universal'), 'CC0')
  assert.equal(licenzaAmmessa('Creative Commons Attribution-ShareAlike 3.0'), null)
  assert.equal(licenzaAmmessa('CC BY-NC 4.0'), null)
  assert.equal(licenzaAmmessa('Creative Commons Attribution 2.5'), 'CC BY 2.5')
  assert.equal(licenzaAmmessa('Creative Commons Attribution 2.0'), null)
})

test('l\'importatore indicizza le raccolte brano per brano, la ricerca li trova e «Archivia» li mette nella libreria una volta sola', async () => {
  const radice = mkdtempSync(join(tmpdir(), 'ng-spartiti-'))
  const arch = join(radice, 'Spartiti'), dati = join(radice, 'dati')
  try {
    // Mutopia: due brani, uno con licenza ShareAlike (fuori)
    mkdirSync(join(arch, 'mutopia', 'Traditional', 'branle'), { recursive: true })
    writeFileSync(join(arch, 'mutopia', 'pacchetto.json'), JSON.stringify({ nome: 'Mutopia', fonte: 'https://www.mutopiaproject.org/' }))
    writeFileSync(join(arch, 'mutopia', 'Traditional', 'branle', 'brano1.rdf'), RDF('Branle de Bourgogne', 'Public Domain', 1))
    writeFileSync(join(arch, 'mutopia', 'Traditional', 'branle', 'brano1.mid'), midi())
    writeFileSync(join(arch, 'mutopia', 'Traditional', 'branle', 'brano2.rdf'), RDF('Gaillarde', 'Creative Commons Attribution-ShareAlike 4.0', 2))
    writeFileSync(join(arch, 'mutopia', 'Traditional', 'branle', 'brano2.mid'), midi())
    // una raccolta di file con la licenza della raccolta, e una con brani.json che ne esclude uno
    mkdirSync(join(arch, 'lieder')); writeFileSync(join(arch, 'lieder', 'pacchetto.json'), JSON.stringify({ nome: 'OpenScore Lieder', autore: 'OpenScore', licenza: 'CC0', fonte: 'https://github.com/OpenScore/Lieder' }))
    writeFileSync(join(arch, 'lieder', 'pavana.musicxml'), XML); writeFileSync(join(arch, 'lieder', 'altro.xml'), '<cose/>')
    mkdirSync(join(arch, 'pdmx')); writeFileSync(join(arch, 'pdmx', 'pacchetto.json'), JSON.stringify({ nome: 'PDMX', fonte: 'https://pnlong.github.io/PDMX.demo/' }))
    writeFileSync(join(arch, 'pdmx', 'a.mid'), midi()); writeFileSync(join(arch, 'pdmx', 'b.mid'), midi())
    writeFileSync(join(arch, 'pdmx', 'brani.json'), JSON.stringify([
      { file: 'a.mid', titolo: 'Folk song from the hills', autore: 'Ada', licenza: 'CC BY 4.0', fonte: 'https://x/a', direttore: { bpm: 112, ruoli: [{ parte: 'P1', ruolo: 'melodia' }] } },
      { file: 'b.mid', titolo: 'Non libero', licenza: 'CC BY-NC 4.0' },
    ]))
    const uscita = execFileSync(process.execPath, ['--no-warnings', 'strumenti/librerie/importa-spartiti.ts', arch], { encoding: 'utf8' })
    assert.match(uscita, /Indice: 3 brani/)
    assert.match(uscita, /fuori: 1 per «Creative Commons Attribution-ShareAlike 4.0»/)
    const indice = JSON.parse(readFileSync(join(arch, 'indice-spartiti.json'), 'utf8')) as VoceSpartito[]
    const branle = indice.find((v) => v.titolo === 'Branle de Bourgogne')!
    assert.deepEqual([branle.id, branle.licenza, branle.metro, branle.tonalita], ['mutopia/Traditional/branle/brano1.mid', 'Public Domain', '3/4', 'Re minore'])
    assert.deepEqual(branle.tag.sort(), ['danza', 'rinascimentale'])
    assert.deepEqual(indice.find((v) => v.raccolta === 'OpenScore Lieder')!.tag, ['danza'])
    assert.deepEqual(indice.find((v) => v.raccolta === 'PDMX')!.tag, ['popolare', 'canto'])

    const ctx = { dati, chiaveCassaforte: join(radice, 'fuori', 'chiave') }
    const fai = async <T>(nome: string, x: unknown = null) => await esegui(ctx, nome, x) as T
    await fai('centralino.collega', { servizio: 'archivio-spartiti', indirizzo: arch })
    const r = await fai<EsitoRicerca>('centralino.cerca', { spina: 'spartiti', parole: 'branle danza' })
    assert.equal(r.risultati[0].titolo, 'Branle de Bourgogne')
    assert.equal(r.risultati[0].licenza, 'Pubblico dominio')
    const x = await fai<Asset>('spartito.archivia', { id: r.risultati[0].id })
    assert.equal(x.libreria, 'spartiti'); assert.match(x.codice, /^sp-/)
    assert.equal(`${x.cartella}/${x.nome}.${x.estensione}`, 'spartiti/danze/branle-de-bourgogne.mid')
    assert.equal(x.revisione.stato, 'in revisione'); assert.equal(x.credito?.licenza, 'Pubblico dominio')
    assert.ok(x.tag.includes('rinascimentale') && x.tag.includes('mutopia') && x.tag.includes('3 quarti') && x.tag.includes('re minore'))
    assert.ok(existsSync(join(dati, 'librerie', 'spartiti', 'danze', 'branle-de-bourgogne.mid')))
    assert.equal((await fai<Asset>('spartito.archivia', { id: r.risultati[0].id })).codice, x.codice)
    assert.equal((await fai<Asset[]>('asset.elenco', { libreria: 'spartiti' })).length, 1)  // lo stesso brano non entra due volte
    const folk = await fai<Asset>('spartito.archivia', { id: 'pdmx/a.mid' })
    assert.deepEqual(JSON.parse(readFileSync(join(dati, 'librerie', folk.cartella, `${folk.nome}.direttore.json`), 'utf8')).bpm, 112)
    await assert.rejects(fai('spartito.archivia', { id: 'pdmx/b.mid' }), /non trovato/)
    await assert.rejects(fai('spartito.archivia', { id: '../fuori.mid' }), /non trovato/)
  } finally { chiudiLibrerie(); rmSync(radice, { recursive: true, force: true }) }
})

test('Wikimedia Commons: la ricerca online dà MIDI con l\'ascolto e scarta lo ShareAlike; «Scarica» ricontrolla la fonte e salva il file', async () => {
  const radice = mkdtempSync(join(tmpdir(), 'ng-commons-'))
  const pagina = (titolo: string, licenza: string) => ({
    title: `File:${titolo}.mid`,
    imageinfo: [{ url: `https://upload.wikimedia.org/wikipedia/commons/a/ab/${titolo}.mid`, descriptionurl: `https://commons.wikimedia.org/wiki/File:${titolo}.mid`,
      extmetadata: { LicenseShortName: { value: licenza }, Artist: { value: '<a href="x">Anonimo</a> (XIV sec.)' }, ImageDescription: { value: 'Medieval dance from a manuscript' } } }],
  })
  const chiamate: string[] = []
  const rete = (async (u: string | URL) => {
    const url = String(u); chiamate.push(url)
    if (url.startsWith('https://upload.wikimedia.org/')) return new Response(midi())
    const q = new URL(url).searchParams
    const pagine = q.get('titles') ? [pagina('Saltarello', 'Public domain')] : [pagina('Saltarello', 'Public domain'), pagina('Lamento', 'CC BY-SA 4.0'), pagina('Trotto', 'CC BY 4.0')]
    return Response.json({ query: { pages: pagine } })
  }) as typeof fetch
  const ctx = { dati: join(radice, 'dati'), chiaveCassaforte: join(radice, 'fuori', 'chiave'), fetch: rete }
  const fai = async <T>(nome: string, x: unknown = null) => await esegui(ctx, nome, x) as T
  try {
    const c = await fai<{ codice: string }>('centralino.collega', { servizio: 'wikimedia' })
    const r = await fai<EsitoRicerca>('centralino.cerca', { spina: 'spartiti', parole: 'saltarello' })
    assert.match(new URL(chiamate[0]).searchParams.get('gsrsearch')!, /^filemime:audio\/midi saltarello$/)
    assert.deepEqual(r.risultati.map((x) => [x.titolo, x.licenza]), [['Saltarello', 'Pubblico dominio'], ['Trotto', 'CC BY 4.0']])
    assert.equal(r.risultati[0].anteprima, 'https://upload.wikimedia.org/wikipedia/commons/transcoded/a/ab/Saltarello.mid/Saltarello.mid.mp3')
    assert.equal(r.risultati[0].autore, 'Anonimo (XIV sec.)')
    assert.deepEqual(r.risultati[0].tag, ['medievale', 'danza'])
    const x = await fai<Asset>('spartito.archivia', { id: r.risultati[0].id, connessione: c.codice })
    assert.equal(`${x.cartella}/${x.nome}.${x.estensione}`, 'spartiti/danze/saltarello.mid')
    assert.equal(x.fonte, 'wikimedia:File:Saltarello.mid')
    assert.equal(x.credito?.servizio, 'Wikimedia Commons')
    assert.ok(x.tag.includes('3 quarti') && x.tag.includes('re minore'))
    assert.ok(existsSync(join(ctx.dati, 'librerie', 'spartiti', 'danze', 'saltarello.mid')))
    assert.equal((await fai<Asset>('spartito.archivia', { id: r.risultati[0].id, connessione: c.codice })).codice, x.codice)
  } finally { chiudiLibrerie(); rmSync(radice, { recursive: true, force: true }) }
})

test('le entità delle schede si decodificano anche ripetute, e Commons troppo carico è un errore dopo un secondo tentativo', async () => {
  const { entita } = await import('../server/centralino/spartiti.ts')
  assert.equal(entita('Rose &amp;amp;amp; Lily &#233; &#x41;'), 'Rose & Lily é A')
  assert.equal(leggiRdfMutopia(RDF('Dances &amp;amp; Airs', 'Public Domain', 3)).titolo, 'Dances & Airs')
  const radice = mkdtempSync(join(tmpdir(), 'ng-commons-carico-'))
  let giri = 0
  const rete = (async () => { giri++; return Response.json({ error: { code: 'cirrussearch-too-busy-error', info: 'busy' } }) }) as unknown as typeof fetch
  const ctx = { dati: join(radice, 'dati'), chiaveCassaforte: join(radice, 'fuori', 'chiave'), fetch: rete, tempoMassimo: 5000 }
  try {
    await esegui(ctx, 'centralino.collega', { servizio: 'wikimedia' })
    const r = await esegui(ctx, 'centralino.cerca', { spina: 'spartiti', parole: 'pavane' }) as EsitoRicerca
    assert.equal(giri, 2)
    assert.equal(r.fonti[0].esito, 'errore')
    assert.match(r.fonti[0].messaggio ?? '', /troppo carico/)
  } finally { chiudiLibrerie(); rmSync(radice, { recursive: true, force: true }) }
})
