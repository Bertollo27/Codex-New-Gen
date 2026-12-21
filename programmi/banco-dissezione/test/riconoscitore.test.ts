// Prove del ponte col riconoscitore a zone (specifiche/009-pelle-vestito.md): riempimento dei non visti, zone di pelle
// e vestito, pezzi, foto scritte con info.json per ultimo, giro completo con un riconoscitore finto ed errori.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { existsSync, mkdtempSync, readFileSync, writeFileSync } from 'node:fs'
import { createServer, type Server } from 'node:http'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { apri, catena, leggiVoce } from '../../comune/src/fascicolo.ts'
import { sha256 } from '../../comune/src/firme.ts'
import { contesto } from '../src/archivio/archivio.ts'
import { ErroreComune } from '../src/archivio/errori.ts'
import { NON_SO, NON_VISTO, PELLE, VESTITO, pezziDaEtichette, riempiVuoti, zoneDaiPezzi, zoneDalRiconoscitore, zonePelleVestito } from '../src/colore/riconoscitore.ts'
import { salda } from '../src/colore/superficie.ts'
import { zoneValide as zoneColoreValide } from '../src/colore/zone.ts'
import { impacchetta } from '../src/colore/bitset.ts'
import { cartellaCompleta, cartellaFoto, chiediCompleta, chiediLavoro, esitoCompleta, fileRisposta, pelleVestito, scriviFotoZone, zoneValide } from '../src/riconoscitore/lavoro.ts'
import { MAI_VISTO, isoleCoperte, isoleFamiglie } from '../src/colore/completa.ts'
import { FATTA, famiglieFacce } from '../src/colore/pattern.ts'

/** Striscia di N quadrati da 1 cm (2 triangoli ciascuno): il triangolo 2i e 2i+1 stanno nel quadrato i. */
function striscia (N = 20) {
  const t: number[] = []
  for (let i = 0; i < N; i++) for (const [a, b] of [[i, 0], [i + 1, 0], [i + 1, 1], [i, 0], [i + 1, 1], [i, 1]]) t.push(a * 0.01, b * 0.01, 0)
  return salda(Float32Array.from(t))
}
const quadrati = (lab: Uint8Array) => Array.from({ length: lab.length / 2 }, (_, i) => lab[i * 2])
const b64 = (u: Uint8Array) => Buffer.from(u).toString('base64')

test('riempiVuoti: i non visti prendono l\'etichetta dei vicini, a giri; i visti restano', () => {
  const s = striscia(), lab = new Uint8Array(s.nt)
  for (let i = 0; i < 4; i++) lab.fill(PELLE, i * 2, i * 2 + 2)          // pelle a sinistra
  for (let i = 14; i < 20; i++) lab.fill(VESTITO, i * 2, i * 2 + 2)       // vestito a destra, in mezzo nessuno
  riempiVuoti(s, lab, 3)
  const q = quadrati(lab)
  assert.ok(q.every((x) => x !== NON_VISTO), q.join(''))
  assert.deepEqual(q.slice(0, 4), [2, 2, 2, 2]); assert.deepEqual(q.slice(14), [3, 3, 3, 3, 3, 3])
  // il confine cade in mezzo ai non visti (ognuno va col lato più vicino)
  const primoV = q.indexOf(3); assert.ok(primoV >= 8 && primoV <= 10, String(primoV))
  // senza nessuna etichetta non cambia niente
  const vuoto = new Uint8Array(s.nt); riempiVuoti(s, vuoto, 3); assert.ok(vuoto.every((x) => x === 0))
})

test('zone di pelle e vestito: «non so» resta a sé, un puntino isolato sparisce, le vuote non diventano zone', () => {
  const s = striscia(), lab = new Uint8Array(s.nt)
  for (let i = 0; i < 10; i++) lab.fill(PELLE, i * 2, i * 2 + 2)
  for (let i = 10; i < 20; i++) lab.fill(VESTITO, i * 2, i * 2 + 2)
  lab[2 * 4] = VESTITO                                   // un puntino di vestito nella pelle
  lab.fill(NON_SO, 2 * 18, 2 * 20)                        // la punta: il riconoscitore non sa
  const { pelle, vestito, nonSo } = zonePelleVestito(s, lab)
  assert.equal(pelle[8], 1, 'il puntino va con la pelle attorno'); assert.equal(vestito[8], 0)
  assert.equal(nonSo.reduce((a, b) => a + b, 0), 4); assert.equal(pelle[38] + vestito[38], 0)
  for (let t = 0; t < s.nt; t++) assert.equal(pelle[t] + vestito[t] + nonSo[t], 1, `triangolo ${t}`)
  const z = zoneDalRiconoscitore(s, lab, { programma: { codice: 'PRG-0009', versione: '1.2' }, impronta: 'abc', quando: 'ieri' })
  assert.deepEqual(z.map((q) => [q.nome, q.materiale]), [['Pelle (riconoscitore)', 'pelle'], ['Vestito (riconoscitore)', 'tessuto'], ['Da decidere (riconoscitore)', 'altro']])
  assert.equal(z[0].passi[0].azione, 'riconoscitore'); assert.equal(z[0].passi[0].impronta, 'abc')
  const soloPelle = new Uint8Array(s.nt).fill(PELLE)
  assert.deepEqual(zoneDalRiconoscitore(s, soloPelle, { programma: { codice: 'P', versione: '1' }, impronta: 'x' }).map((q) => q.nome), ['Pelle (riconoscitore)'])
})

test('pezzi: ogni pezzo una zona «da taggare», i non visti coi vicini', () => {
  const s = striscia(), lab = new Uint8Array(s.nt)
  lab.fill(1, 0, 6); lab.fill(2, 20, 26); lab.fill(3, 36, 40)    // 3 pezzi, buchi in mezzo
  const p = pezziDaEtichette(s, lab, 3)
  assert.equal(p.length, 3); for (let t = 0; t < s.nt; t++) assert.equal(p[0][t] + p[1][t] + p[2][t], 1)
  const z = zoneDaiPezzi(s, lab, { n: 4, quando: 'ieri' })        // il pezzo 4 non ha triangoli: niente zona
  assert.deepEqual(z.map((q) => [q.nome, q.materiale]), [['Pezzo 1', 'da taggare'], ['Pezzo 2', 'da taggare'], ['Pezzo 3', 'da taggare']])
})

const PNG = Uint8Array.from([0x89, 0x50, 0x4e, 0x47, 1, 2, 3])
const foto = (nfacce = 40, lato = 64) => ({ lato, nfacce, viste: [0, 45].map((angolo) => ({ angolo, col: PNG, id: new Uint8Array(lato * lato * 4) })), facce: new Uint8Array(nfacce * 12) })
const nuovo = () => { const ctx = contesto(mkdtempSync(join(tmpdir(), 'banco-ric-'))); return { ctx, codice: apri(ctx, { nome: 'h.glb', impronta: sha256('h'), byte: 1 }).fascicolo.codice } }
const errore = (codice: string) => (e: unknown) => e instanceof ErroreComune && e.codice === codice

test('foto per il riconoscitore: si controllano, si scrivono nel fascicolo, info.json dice dove rispondere', () => {
  const { ctx, codice } = nuovo()
  assert.throws(() => scriviFotoZone(ctx, { codice, nome: 'h.glb', foto: { ...foto(), lato: 3 } }), errore('BD-0016'))
  assert.throws(() => scriviFotoZone(ctx, { codice, nome: 'h.glb', foto: { ...foto(), viste: [{ angolo: 0, col: new Uint8Array(4), id: new Uint8Array(64 * 64 * 4) }] } }), errore('BD-0016'))
  assert.throws(() => scriviFotoZone(ctx, { codice, nome: 'h.glb', foto: { ...foto(), facce: new Uint8Array(5) } }), errore('BD-0016'))
  const r = scriviFotoZone(ctx, { codice, nome: 'h.glb', foto: foto() }), dir = cartellaFoto(ctx, codice)
  assert.equal(r.cartella, dir); assert.ok(dir.includes(join('fascicoli', codice, 'riconoscitore', '_zone', codice)))
  for (const f of ['col_0.png', 'id_0.bin', 'col_45.png', 'id_45.bin', 'facce.bin']) assert.ok(existsSync(join(dir, f)), f)
  const info = JSON.parse(readFileSync(join(dir, 'info.json'), 'utf8'))
  assert.deepEqual({ ...info, banco: undefined }, { LATO: 64, angoli: [0, 45], nfacce: 40, chiave: codice, modello: 'h.glb', banco: undefined })
  assert.equal(info.banco, fileRisposta(ctx, codice))
})

const risposta = (nfacce: number, lab = new Uint8Array(nfacce).fill(PELLE)) => ({ formato: 'zone/1', lab: b64(lab), facce: nfacce, programma: { codice: 'PRG-0009', versione: '1.2' }, impronta: 'imp1', conta: { pelle: nfacce }, quando: '2026-12-21T03:00:00' })

test('risposta del riconoscitore: formato, lunghezza e etichette si controllano (BD-0019)', () => {
  assert.equal(zoneValide(risposta(10), 10).impronta, 'imp1')
  assert.throws(() => zoneValide(risposta(10), 11), errore('BD-0019'))
  assert.throws(() => zoneValide({ ...risposta(10), formato: 'zone/2' }, 10), errore('BD-0019'))
  assert.throws(() => zoneValide(risposta(4, Uint8Array.from([0, 1, 2, 9])), 4), errore('BD-0019'))
})

/** Un riconoscitore finto: annota i lavori chiesti e, se «risponde», scrive la voce zone nel file indicato da info.json. */
async function finto (risponde: boolean): Promise<{ server: Server; lavori: string[] }> {
  const lavori: string[] = []
  const server = createServer((req, res) => {
    let corpo = ''; req.on('data', (c) => { corpo += c }); req.on('end', () => {
      if (req.method !== 'POST' || req.url !== '/lavoro') { res.writeHead(404).end(); return }
      const { cartella } = JSON.parse(corpo); lavori.push(cartella)
      const info = JSON.parse(readFileSync(join(cartella, 'info.json'), 'utf8'))
      if (risponde) writeFileSync(info.banco, JSON.stringify({ formato: 'banco-analisi/1', chiave: info.chiave, zone: risposta(info.nfacce) }))
      res.writeHead(200, { 'content-type': 'application/json' }).end('{"messo":true}')
    })
  })
  await new Promise<void>((ok) => server.listen(0, '127.0.0.1', ok))
  process.env.BANCO_RICONOSCITORE = `http://127.0.0.1:${(server.address() as { port: number }).port}`
  return { server, lavori }
}

test('giro completo: foto una volta, lavoro chiesto, risposta salvata come voce «zone», poi basta', async () => {
  const { ctx, codice } = nuovo(), { server, lavori } = await finto(false)
  let scatti = 0
  const giro = (avvia: boolean) => pelleVestito(ctx, { codice, nome: 'h.glb', avvia, foto: async () => { scatti++; return foto() } })
  try {
    assert.equal((await giro(false)).stato, 'in corso'); assert.equal(scatti, 0, 'senza «avvia» niente foto')
    const r1 = await giro(true)
    assert.equal(r1.stato, 'in corso'); assert.equal(scatti, 1); assert.deepEqual(lavori, [cartellaFoto(ctx, codice)])
    await giro(true); assert.equal(scatti, 1, 'le foto non si rifanno'); assert.equal(lavori.length, 2)
    // il riconoscitore risponde
    writeFileSync(fileRisposta(ctx, codice), JSON.stringify({ formato: 'banco-analisi/1', chiave: codice, zone: risposta(40) }))
    const r2 = await giro(false)
    assert.equal(r2.stato, 'fatto'); assert.equal(r2.catena.find((s) => s.voce === 'zone')?.stato, 'fatto')
    const v = leggiVoce(ctx, { codice, voce: 'zone' })
    assert.equal(v.versione, 'ric-1.2'); assert.deepEqual(v.parametri, { programma: 'PRG-0009', impronta: 'imp1' })
    assert.equal((v.dati as { lab: string }).lab, risposta(40).lab)
    assert.equal((await giro(true)).stato, 'fatto'); assert.equal(lavori.length, 2, 'voce fatta: niente lavoro nuovo')
  } finally { server.close() }
})

test('risposta per un altro modello: errore, la voce non entra', async () => {
  const { ctx, codice } = nuovo(), { server } = await finto(false)
  try {
    await pelleVestito(ctx, { codice, nome: 'h.glb', avvia: true, foto: async () => foto() })
    writeFileSync(fileRisposta(ctx, codice), JSON.stringify({ zone: risposta(39) }))
    await assert.rejects(pelleVestito(ctx, { codice, nome: 'h.glb', avvia: false, foto: async () => foto() }), errore('BD-0019'))
    assert.equal(catena(ctx, codice).find((s) => s.voce === 'zone')?.stato, 'manca')
  } finally { server.close() }
})

test('riconoscitore spento: BD-0018, le foto restano per il «Riprova»', async () => {
  const { server } = await finto(true); server.close()               // la porta adesso non risponde
  await new Promise((ok) => server.once('close', ok))
  const { ctx, codice } = nuovo()
  await assert.rejects(pelleVestito(ctx, { codice, nome: 'h.glb', avvia: true, foto: async () => foto() }), errore('BD-0018'))
  assert.ok(existsSync(join(cartellaFoto(ctx, codice), 'info.json')))
  await assert.rejects(chiediLavoro('/non/esiste', 300), errore('BD-0018'))
  // riacceso, il riconoscitore finto risponde subito: si salva al giro dopo
  const { server: s2 } = await finto(true)
  try {
    assert.equal((await pelleVestito(ctx, { codice, nome: 'h.glb', avvia: true, foto: async () => assert.fail('niente foto nuove') })).stato, 'in corso')
    assert.equal((await pelleVestito(ctx, { codice, nome: 'h.glb', avvia: false, foto: async () => foto() })).stato, 'fatto')
  } finally { s2.close() }
})

test('zone del colore: gli automatismi già messi si ricordano nel fascicolo (una volta, senza doppioni)', () => {
  const zona = { id: 'z-1', nome: 'Pelle (riconoscitore)', materiale: 'pelle', nascosta: false, spenta: false, passi: [], n: 1, facce: impacchetta(Uint8Array.from([1, 0, 0])) }
  const z = zoneColoreValide({ formato: 'zone-colore/1', triangoli: 3, zone: [zona], applicate: ['riconoscitore:imp1', 'pezzi', 'pezzi'] })
  assert.deepEqual(z.applicate, ['riconoscitore:imp1', 'pezzi'])
  assert.equal(zoneColoreValide({ formato: 'zone-colore/1', triangoli: 3, zone: [] }).applicate, undefined, 'le zone di prima restano valide')
  assert.deepEqual(zoneColoreValide({ formato: 'zone-colore/1', triangoli: 3, zone: [], applicate: ['riconoscitore:imp1'] }).applicate, ['riconoscitore:imp1'], 'anche se Nico ha tolto tutte le zone')
  assert.throws(() => zoneColoreValide({ formato: 'zone-colore/1', triangoli: 3, zone: [], applicate: [3] }), errore('BC-0001'))
})

test('isole dei pattern: stessa famiglia e un punto in comune; FATTA fuori', () => {
  const s = striscia(), famT = new Uint8Array(s.nt)
  famT.fill(0, 0, 10); famT.fill(1, 10, 20); famT.fill(0, 20, 30); famT.fill(FATTA, 30, 40)
  const r = isoleFamiglie(s, famT)
  assert.equal(new Set(Array.from(r.slice(0, 10))).size, 1); assert.equal(new Set(Array.from(r.slice(20, 30))).size, 1)
  assert.notEqual(r[0], r[20], 'la stessa famiglia staccata è un\'altra isola'); assert.notEqual(r[0], r[10])
  assert.ok(Array.from(r.slice(30)).every((x) => x === -1))
})

test('🧠 completa: entrano le isole coperte ≥ 60%, non quelle già per metà nella scelta, non le mai viste', () => {
  const s = striscia(), famT = new Uint8Array(s.nt)
  famT.fill(0, 0, 10); famT.fill(1, 10, 20); famT.fill(2, 20, 30); famT.fill(3, 30, 40)
  // famiglie per punto: ogni punto prende la famiglia del suo triangolo a sinistra (come famigliePunti, abbastanza qui)
  const fam = new Uint8Array(s.nv).fill(FATTA); for (let t = 0; t < s.nt; t++) for (let k = 0; k < 3; k++) { const v = s.sald[t * 3 + k]; if (fam[v] === FATTA || famT[t] < fam[v]) fam[v] = famT[t] }
  const scelta = new Uint8Array(s.nt); scelta.fill(1, 0, 8)           // il campione: quasi tutta la famiglia 0
  const cop = new Uint8Array(s.nt).fill(MAI_VISTO)
  cop.fill(90, 0, 10); cop.fill(70, 10, 20); cop.fill(40, 20, 30)      // la 3 mai vista
  const x = isoleCoperte(s, fam, scelta, cop)
  const prese = Array.from(x.facce).map((v, t) => v ? t : -1).filter((t) => t >= 0)
  assert.ok(prese.length > 0 && prese.every((t) => !scelta[t]), 'solo triangoli nuovi')
  // ai confini un triangolo va con la famiglia della maggioranza dei suoi punti: si guarda la famiglia per triangolo
  const ft = famiglieFacce(s, fam)
  assert.ok(prese.every((t) => ft[t] === 1), 'la 2 (40%) e la 3 (mai vista) no, la 0 è già nella scelta')
  assert.deepEqual(prese, Array.from(ft).map((f, t) => f === 1 ? t : -1).filter((t) => t >= 0), 'la famiglia 1 (70%) entra tutta')
  assert.equal(x.n, prese.length)
  assert.equal(isoleCoperte(s, fam, scelta, cop, 0.75).n, 0, 'con soglia 75% niente')
})

test('🧠 completa col riconoscitore finto: lavoro scritto, esito atteso, errori', async () => {
  const { ctx, codice } = nuovo(), { server, lavori } = await finto(false)
  try {
    const campione = Buffer.from(new Uint8Array(40).fill(1, 0, 5)).toString('base64')
    await assert.rejects(chiediCompleta(ctx, { codice, nome: 'h.glb', campione: Buffer.from(new Uint8Array(40)).toString('base64'), foto: async () => foto() }), errore('BC-0001'))
    await assert.rejects(chiediCompleta(ctx, { codice, nome: 'h.glb', campione: Buffer.from(new Uint8Array(39)).toString('base64'), foto: async () => foto() }), errore('BC-0001'))
    const r = await chiediCompleta(ctx, { codice, nome: 'h.glb', campione, foto: async () => assert.fail('foto già fatte') })
    assert.equal(r.campione, 5); const dir = cartellaCompleta(ctx, codice, r.lavoro); assert.equal(lavori.at(-1), dir)
    const info = JSON.parse(readFileSync(join(dir, 'info.json'), 'utf8'))
    assert.deepEqual(info, { tipo: 'completa', formato: 'completa/1', chiave: codice, modello: 'h.glb', nfacce: 40, campione: 5, foto: `_zone/${codice}` })
    assert.equal(readFileSync(join(dir, 'campione.bin')).length, 40)
    assert.deepEqual(esitoCompleta(ctx, { codice, lavoro: r.lavoro }), { copertura: null })
    assert.throws(() => esitoCompleta(ctx, { codice, lavoro: '../../x' }), errore('BC-0001'))
    writeFileSync(join(dir, 'copertura.bin'), new Uint8Array(40).fill(80)); writeFileSync(join(dir, 'fatto.json'), '{"secondi":3}')
    assert.equal(Buffer.from(esitoCompleta(ctx, { codice, lavoro: r.lavoro }).copertura!, 'base64')[0], 80)
    writeFileSync(join(dir, 'copertura.bin'), new Uint8Array(39)); assert.throws(() => esitoCompleta(ctx, { codice, lavoro: r.lavoro }), errore('BD-0019'))
    writeFileSync(join(dir, 'fatto.json'), '{"errore":"SAM senza memoria"}'); assert.throws(() => esitoCompleta(ctx, { codice, lavoro: r.lavoro }), errore('BD-0020'))
  } finally { server.close() }
})
