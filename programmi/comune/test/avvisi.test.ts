// Prove degli avvisi delle note (avvisi.ts): spento di base, coda sul disco, invio alla posta della casella col tipo
// «banco», ritenta con pausa crescente senza rete, la foto si toglie se non ci sta, la chiave non finisce mai su disco.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { mkdtempSync, readdirSync, readFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { Avvisi, CARTELLA_AVVISI, impostazioniAvvisi, MAX_VOCE, PAUSA_BASE, statoLeggibile, voceDiNota, type Nota } from '../src/avvisi.ts'

const CHIAVE = 'abcdef0123456789.segreta'
const nota = (id = 'n-001', extra: Partial<Nota> = {}): Nota => ({
  id, banco: { codice: 'banco-scultura', nome: 'Banco scultura' }, scheda: { codice: 'TAV-0008', nome: 'Archetipi 0' },
  testo: 'Il ginocchio piega al contrario', modello: 'reale-normale-uomo', punto: [0.1, 0.5, 0], ...extra,
})

function finta (risposte: ({ ok: boolean; status: number } | 'giù')[]) {
  const chiamate: { indirizzo: string; headers: Record<string, string>; body: any }[] = []
  const invia = async (indirizzo: string, init: { headers: Record<string, string>; body: string }) => {
    chiamate.push({ indirizzo, headers: init.headers, body: JSON.parse(init.body) })
    const r = risposte.shift() ?? { ok: true, status: 200 }
    if (r === 'giù') throw new TypeError('fetch failed')
    return r
  }
  return { invia, chiamate }
}

test('impostazioni: spento di base, serve https e una chiave', () => {
  assert.deepEqual(impostazioniAvvisi({}), { acceso: false, indirizzo: null, chiave: null })
  assert.equal(impostazioniAvvisi({ avvisi: 'si' }).acceso, false)
  const i = impostazioniAvvisi({ avvisi: true, casella: { indirizzo: 'https://casella.esempio/', chiave: CHIAVE } })
  assert.deepEqual(i, { acceso: true, indirizzo: 'https://casella.esempio', chiave: CHIAVE })
  assert.equal(impostazioniAvvisi({ avvisi: true, casella: { indirizzo: 'http://casella.esempio', chiave: CHIAVE } }).indirizzo, null)
})

test('la voce per la casella: tipo banco, voce banco/<banco>/<scheda>, titolo leggibile; la foto si toglie se non ci sta', () => {
  const { voce, fotoTolta } = voceDiNota(nota('n-002', { rispondiA: 'r-9' }))
  assert.equal(voce.tipo, 'banco'); assert.equal(voce.voce, 'banco/banco-scultura/TAV-0008')
  assert.equal(voce.titolo, 'Banco scultura · Archetipi 0 · Il ginocchio piega al contrario')
  assert.equal(voce.rispondiA, 'r-9'); assert.equal(fotoTolta, false)
  const grande = voceDiNota(nota('n-003', { foto: 'data:image/webp;base64,' + 'A'.repeat(30_000) }))
  assert.equal(grande.fotoTolta, true); assert.equal(grande.voce.foto, undefined)
  const piccola = voceDiNota(nota('n-004', { foto: 'data:image/webp;base64,AAAA' }))
  assert.equal(piccola.voce.foto, 'data:image/webp;base64,AAAA')
  const lunga = voceDiNota(nota('n-005', { testo: 'x'.repeat(40_000) }))
  assert.ok(JSON.stringify(lunga.voce).length <= MAX_VOCE)
  assert.throws(() => voceDiNota(nota('a b')), /id della nota non valido/)
})

test('spento: la nota resta in coda e non parte; acceso: parte con la chiave e diventa «inviata»', async () => {
  const d = mkdtempSync(join(tmpdir(), 'avvisi-')), f = finta([])
  let imp = impostazioniAvvisi({})
  const av = new Avvisi(d, () => imp, f.invia as any)
  await av.metti(nota()); await av.giro()
  assert.equal(f.chiamate.length, 0)
  assert.equal((await av.elenco())[0].stato, 'in_attesa')
  imp = impostazioniAvvisi({ avvisi: true, casella: { indirizzo: 'https://casella.esempio', chiave: CHIAVE } })
  assert.equal(await av.giro(), 1)
  assert.equal(f.chiamate[0].indirizzo, 'https://casella.esempio/v1/master/posta')
  assert.equal(f.chiamate[0].headers.authorization, `Bearer ${CHIAVE}`)
  assert.equal(f.chiamate[0].body.voci[0].id, 'n-001')
  const [a] = await av.elenco()
  assert.equal(a.stato, 'inviata'); assert.equal(statoLeggibile(a).testo, 'inviata a Claude')
  for (const n of readdirSync(join(d, CARTELLA_AVVISI, 'coda'))) assert.ok(!readFileSync(join(d, CARTELLA_AVVISI, 'coda', n), 'utf8').includes('segreta'), 'la chiave non va mai su disco')
  assert.equal(await av.giro(), 0, 'una nota inviata non riparte')
})

test('senza rete o con la casella che rifiuta: ritenta più tardi con pausa crescente, poi parte', async () => {
  const d = mkdtempSync(join(tmpdir(), 'avvisi-')), f = finta(['giù', { ok: false, status: 500 }])
  let t = 1_000_000
  const imp = impostazioniAvvisi({ avvisi: true, casella: { indirizzo: 'https://casella.esempio', chiave: CHIAVE } })
  const av = new Avvisi(d, () => imp, f.invia as any, () => t)
  await av.metti(nota()); await av.giro()
  let [a] = await av.elenco()
  assert.equal(a.stato, 'in_attesa'); assert.equal(a.tentativi, 1); assert.equal(a.prossimo, t + PAUSA_BASE)
  assert.ok(!a.errore!.includes('segreta'))
  assert.equal(await av.giro(), 0); assert.equal(f.chiamate.length, 1, 'prima della pausa non ritenta')
  t += PAUSA_BASE; await av.giro();[a] = await av.elenco()
  assert.equal(a.tentativi, 2); assert.equal(a.prossimo, t + 2 * PAUSA_BASE); assert.equal(a.errore, 'la casella ha risposto 500')
  t += 2 * PAUSA_BASE; assert.equal(await av.giro(), 1);[a] = await av.elenco()
  assert.equal(a.stato, 'inviata'); assert.equal(a.errore, undefined)
})

test('letta e risposta si segnano e si leggono', async () => {
  const d = mkdtempSync(join(tmpdir(), 'avvisi-'))
  const av = new Avvisi(d, () => impostazioniAvvisi({}), (async () => ({ ok: true, status: 200 })) as any)
  await av.metti(nota())
  const a = await av.segna('n-001', 'risposta', 'Sistemato nella 0.9.1')
  assert.equal(a!.risposta!.testo, 'Sistemato nella 0.9.1'); assert.equal(statoLeggibile(a!).simbolo, '💬')
  assert.equal(await av.segna('non-c-e', 'letta'), null)
})
