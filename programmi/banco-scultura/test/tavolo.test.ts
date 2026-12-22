// Prove del tavolo dei modelli e delle cartelle dei modelli studio, su cartelle temporanee vere.
import assert from 'node:assert/strict'
import { mkdirSync, mkdtempSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { test } from 'node:test'
import { esegui } from '../src/laboratorio/azioni.ts'
import type { CartellaStudio, FileModello, ModelloTavolo, Tavolo } from '../src/laboratorio/tavolo.ts'
import { aggiungiStudio } from '../src/laboratorio/tavolo.ts'
import { cartellaDati } from '../src/programma/cartella-dati.ts'
import { codiceErrore, codiceErroreA, nuovo } from './aiuto.ts'

/** Una cartella di modelli studio finta: due corpi a pezzi e un modello sciolto. */
function studio () {
  const c = mkdtempSync(join(tmpdir(), 'scultura-studio-'))
  for (const [d, ff] of [['anatomico-maschile', ['destro.glb', 'sinistro.glb', 'fondo.glb']], ['anatomico-femminile', ['destro.glb', 'fondo.glb', 'note.txt']]] as const) {
    mkdirSync(join(c, d)); for (const f of ff) writeFileSync(join(c, d, f), 'x')
  }
  writeFileSync(join(c, 'sedia.obj'), 'v 0 0 0\n'); writeFileSync(join(c, 'leggimi.md'), '#')
  return c
}

test('ogni finestra ha il suo tavolo: due modelli distinti sullo stesso tavolo, l\'altro tavolo resta vuoto', async () => {
  const ctx = nuovo(), c = studio()
  const t1 = esegui(ctx, 'tavolo.nuovo') as Tavolo, t2 = esegui(ctx, 'tavolo.nuovo') as Tavolo
  assert.deepEqual([t1.codice, t2.codice], ['TAV-0001', 'TAV-0002'])
  const uomo = await esegui(ctx, 'tavolo.metti', { tavolo: t1.codice, file: ['destro', 'sinistro', 'fondo'].map((f) => join(c, 'anatomico-maschile', f + '.glb')) }) as ModelloTavolo
  const donna = await esegui(ctx, 'tavolo.metti', { tavolo: t1.codice, file: [join(c, 'anatomico-femminile', 'destro.glb')], nome: 'Donna' }) as ModelloTavolo
  assert.equal(uomo.nome, 'anatomico-maschile'); assert.equal(uomo.codice, 'MOD-0001'); assert.equal(donna.codice, 'MOD-0002')
  assert.equal((esegui(ctx, 'tavolo.leggi', { tavolo: t1.codice }) as Tavolo).modelli.length, 2)
  assert.equal((esegui(ctx, 'tavolo.leggi', { tavolo: t2.codice }) as Tavolo).modelli.length, 0)
  assert.deepEqual(esegui(ctx, 'tavolo.elenco'), ['TAV-0001', 'TAV-0002'])
  const ff = esegui(ctx, 'tavolo.file', { tavolo: t1.codice, codice: uomo.codice }) as FileModello[]
  assert.deepEqual(ff.map((f) => f.nome), ['destro.glb', 'sinistro.glb', 'fondo.glb']); assert.equal(ff[0].byte.length, 1)
})

test('il tavolo si cambia, si riordina, ricorda la scultura e toglie solo il segno', async () => {
  const ctx = nuovo(), c = studio(), tav = 'TAV-0001'
  const a = await esegui(ctx, 'tavolo.metti', { tavolo: tav, file: [join(c, 'sedia.obj')] }) as ModelloTavolo
  const b = await esegui(ctx, 'tavolo.metti', { tavolo: tav, file: [join(c, 'anatomico-femminile', 'fondo.glb')] }) as ModelloTavolo
  esegui(ctx, 'tavolo.cambia', { tavolo: tav, codice: a.codice, visibile: false, creta: true })
  esegui(ctx, 'tavolo.sposta', { tavolo: tav, codice: b.codice, verso: -1 })
  esegui(ctx, 'tavolo.scultura', { tavolo: tav, codice: 'SCU-0003' })
  let t = esegui(ctx, 'tavolo.leggi', { tavolo: tav }) as Tavolo
  assert.deepEqual(t.modelli.map((m) => m.codice), [b.codice, a.codice]); assert.equal(t.modelli[1].visibile, false); assert.equal(t.modelli[1].creta, true); assert.equal(t.scultura, 'SCU-0003')
  t = esegui(ctx, 'tavolo.togli', { tavolo: tav, codice: a.codice }) as Tavolo
  assert.deepEqual(t.modelli.map((m) => m.codice), [b.codice])
})

test('file sbagliati, percorsi relativi e modelli sconosciuti non entrano (BS-0010, BS-0011)', async () => {
  const ctx = nuovo(), c = studio(), tav = 'TAV-0001'
  assert.equal(await codiceErroreA(async () => esegui(ctx, 'tavolo.metti', { tavolo: tav, file: [join(c, 'leggimi.md')] })), 'BS-0010')
  assert.equal(await codiceErroreA(async () => esegui(ctx, 'tavolo.metti', { tavolo: tav, file: ['sedia.obj'] })), 'BS-0010')
  assert.equal(await codiceErroreA(async () => esegui(ctx, 'tavolo.metti', { tavolo: tav, file: [join(c, 'manca.glb')] })), 'BS-0010')
  assert.equal(await codiceErroreA(async () => esegui(ctx, 'tavolo.metti', { tavolo: tav, file: [] })), 'BS-0010')
  assert.equal(codiceErrore(() => esegui(ctx, 'tavolo.file', { tavolo: tav, codice: 'MOD-0042' })), 'BS-0011')
  assert.equal(codiceErrore(() => esegui(ctx, 'tavolo.leggi', { tavolo: '../fuori' })), 'BS-0011')
})

test('le cartelle studio si sfogliano: sottocartelle coi loro modelli e modelli sciolti; le altre estensioni no', () => {
  const ctx = nuovo(), c = studio()
  assert.equal(codiceErrore(() => esegui(ctx, 'studio.togli', { cartella: c })), 'BS-0012')
  aggiungiStudio(ctx, c); aggiungiStudio(ctx, c)
  assert.deepEqual(esegui(ctx, 'studio.cartelle'), [c])
  const [s] = esegui(ctx, 'studio.sfoglia') as CartellaStudio[]
  assert.deepEqual(s.gruppi.map((g) => [g.nome.replaceAll('\\', '/'), g.file.length]), [[s.nome, 1], ['anatomico-femminile', 2], ['anatomico-maschile', 3]])
  assert.deepEqual(esegui(ctx, 'studio.togli', { cartella: c }), [])
})

test('la cartella dei dati: variabile, poi impostazioni.json, poi Documenti', () => {
  const u = mkdtempSync(join(tmpdir(), 'scultura-utente-'))
  assert.equal(cartellaDati('/prova', u, '/doc'), '/prova')
  assert.equal(cartellaDati(undefined, u, '/doc'), join('/doc', 'Banco di scultura'))
  writeFileSync(join(u, 'impostazioni.json'), JSON.stringify({ dati: '/dati/scultura' }))
  assert.equal(cartellaDati(undefined, u, '/doc'), '/dati/scultura')
  writeFileSync(join(u, 'impostazioni.json'), '\uFEFF' + JSON.stringify({ dati: '/dati/bom' }))
  assert.equal(cartellaDati(undefined, u, '/doc'), '/dati/bom')   // scritto da PowerShell col BOM
  writeFileSync(join(u, 'impostazioni.json'), '{rotto')
  const diario: string[] = []
  assert.equal(cartellaDati(undefined, u, '/doc', (r) => diario.push(r)), join('/doc', 'Banco di scultura'))
  assert.match(diario[0], /non lette/)   // il motivo resta in avvio.log
})

test('all\'avvio si riapre l\'ultimo tavolo usato, non il più nuovo; il riassunto dice cosa c\'è sopra', async () => {
  const { ricordaUltimo, ultimo } = await import('../src/laboratorio/tavolo.ts')
  const ctx = nuovo(), c = studio()
  esegui(ctx, 'tavolo.nuovo'); esegui(ctx, 'tavolo.nuovo')
  await esegui(ctx, 'tavolo.metti', { tavolo: 'TAV-0001', file: [join(c, 'sedia.obj')] })
  assert.equal(ultimo(ctx), 'TAV-0002')
  ricordaUltimo(ctx, 'TAV-0001'); esegui(ctx, 'tavolo.nuovo')
  assert.equal(ultimo(ctx), 'TAV-0001')
  assert.deepEqual(esegui(ctx, 'tavolo.riassunto'), [{ codice: 'TAV-0001', modelli: ['sedia'] }, { codice: 'TAV-0002', modelli: [] }, { codice: 'TAV-0003', modelli: [] }])
})

test('il ritocco col pennello si salva nel banco, mai sopra l\'originale; si torna all\'originale (BS-0020)', async () => {
  const ctx = nuovo(), c = studio(), f = join(c, 'anatomico-maschile', 'destro.glb')
  esegui(ctx, 'tavolo.nuovo')
  const m = await esegui(ctx, 'tavolo.metti', { tavolo: 'TAV-0001', file: [f] }) as ModelloTavolo
  const glb = (n: number) => { const b = new Uint8Array(40); new DataView(b.buffer).setUint32(0, 0x46546c67, true); b[20] = n; return b }
  for (let i = 1; i <= 7; i++) esegui(ctx, 'tavolo.ritocco', { tavolo: 'TAV-0001', codice: m.codice, byte: glb(i) })
  const t = esegui(ctx, 'tavolo.leggi', { tavolo: 'TAV-0001' }) as Tavolo, r = t.modelli[0]
  assert.deepEqual(r.originale, [f]); assert.equal(r.ritocchi, 7); assert.match(r.file[0], /ritocchi.TAV-0001-MOD-0001.r0007\.glb$/)
  const ff = esegui(ctx, 'tavolo.file', { tavolo: 'TAV-0001', codice: m.codice }) as FileModello[]
  assert.equal(ff[0].byte[20], 7)
  const { readdirSync, readFileSync } = await import('node:fs')
  assert.equal(readdirSync(join(ctx.dati, 'ritocchi', 'TAV-0001-MOD-0001')).length, 5)   // restano gli ultimi 5
  assert.equal(readFileSync(f, 'utf8'), 'x')                                                // l'originale non si tocca
  assert.equal(codiceErrore(() => esegui(ctx, 'tavolo.ritocco', { tavolo: 'TAV-0001', codice: m.codice, byte: new Uint8Array(40) })), 'BS-0020')
  const o = esegui(ctx, 'tavolo.originale', { tavolo: 'TAV-0001', codice: m.codice }) as ModelloTavolo
  assert.deepEqual(o.file, [f]); assert.equal(o.originale, undefined)
})

test('schede: il tavolo ha un nome, e le schede aperte si ricordano per il prossimo avvio', async () => {
  const { aperti, ricordaAperti } = await import('../src/laboratorio/tavolo.ts')
  const ctx = nuovo()
  const a = esegui(ctx, 'tavolo.nuovo', { nome: '  Confronto normale  ' }) as Tavolo, b = esegui(ctx, 'tavolo.nuovo') as Tavolo
  assert.equal(a.nome, 'Confronto normale'); assert.equal(b.nome, undefined)
  assert.equal((esegui(ctx, 'tavolo.nome', { tavolo: b.codice, nome: 'Obesi' }) as Tavolo).nome, 'Obesi')
  assert.equal((esegui(ctx, 'tavolo.leggi', { tavolo: b.codice }) as Tavolo).nome, 'Obesi')
  assert.equal((esegui(ctx, 'tavolo.nome', { tavolo: b.codice, nome: ' ' }) as Tavolo).nome, undefined)   // vuoto = torna il codice
  assert.deepEqual((esegui(ctx, 'tavolo.riassunto') as { nome?: string }[]).map((t) => t.nome), ['Confronto normale', undefined])
  // senza ricordo: l'ultimo tavolo; col ricordo: tutte le schede, con davanti quella giusta; i tavoli spariti si saltano
  assert.deepEqual(aperti(ctx), { aperti: [b.codice], davanti: b.codice })
  ricordaAperti(ctx, [b.codice, a.codice], a.codice)
  assert.deepEqual(aperti(ctx), { aperti: [b.codice, a.codice], davanti: a.codice })
  writeFileSync(join(ctx.dati, 'tavoli', 'aperti.json'), JSON.stringify({ aperti: ['TAV-0099', a.codice], davanti: 'TAV-0099' }))
  assert.deepEqual(aperti(ctx), { aperti: [a.codice], davanti: a.codice })
  assert.throws(() => esegui(ctx, 'tavolo.nome', { tavolo: 'TAV-xx', nome: 'a' }))
})

test('le cartelle archiviate nella libreria non compaiono più fra le cartelle di modelli (con le loro sottocartelle)', () => {
  const ctx = nuovo(), c = studio()
  mkdirSync(join(c, 'anatomico-maschile', 'vecchio')); writeFileSync(join(c, 'anatomico-maschile', 'vecchio', 'x.glb'), 'x')
  writeFileSync(join(c, 'anatomico-maschile', '_scheda.json'), JSON.stringify({ commenti: [], archiviato: true }))
  aggiungiStudio(ctx, c)
  const g = (esegui(ctx, 'studio.sfoglia') as CartellaStudio[])[0].gruppi.map((x) => x.nome)
  assert.ok(!g.some((n) => n.startsWith('anatomico-maschile')), g.join(', '))
  assert.ok(g.includes('anatomico-femminile'))
})

test('senza scultura la chat è del tavolo: nota, puntina e freccia numerate, le legge Claude', () => {
  const ctx = nuovo(), t = esegui(ctx, 'tavolo.nuovo') as Tavolo
  esegui(ctx, 'tavolo.scrivi', { tavolo: t.codice, testo: 'spalle più larghe' })
  esegui(ctx, 'tavolo.scrivi', { tavolo: t.codice, testo: 'qui', punto: [0, 0.1, 1.5], masse: ['MOD-0001 uomo'] })
  const c = esegui(ctx, 'tavolo.scrivi', { tavolo: t.codice, testo: 'da qui a qui', freccia: [[0, 0, 1], [0, 0.1, 1]] }) as { pin?: number, perClaude?: boolean }[]
  assert.deepEqual(c.map((m) => m.pin), [undefined, 1, 2]); assert.ok(c.every((m) => m.perClaude))
  assert.equal((esegui(ctx, 'tavolo.chat', { tavolo: t.codice }) as unknown[]).length, 3)
  assert.equal(codiceErrore(() => esegui(ctx, 'tavolo.scrivi', { tavolo: t.codice, testo: ' ' })), 'BS-0007')
})

test('una nota del tavolo parte verso gli avvisi a Claude con scheda, modello e punto', async () => {
  const ctx = nuovo(), messe: unknown[] = []
  ctx.avvisi = { metti: async (n) => { messe.push(n) }, elenco: async () => [], acceso: () => true }
  const t = esegui(ctx, 'tavolo.nuovo', { nome: 'Prova' }) as Tavolo
  esegui(ctx, 'tavolo.scrivi', { tavolo: t.codice, testo: 'stoffa troppo rigida', punto: [0, 1, 0.1], masse: ['MOD-0003 mantello'] })
  assert.deepEqual(messe, [{ id: `${t.codice}-m0001`, scheda: { codice: t.codice, nome: 'Prova' }, testo: 'stoffa troppo rigida', modello: 'MOD-0003 mantello', punto: [0, 1, 0.1], freccia: undefined }])
  const r = await esegui(ctx, 'tavolo.avvisi', { tavolo: t.codice }) as { acceso: boolean }
  assert.equal(r.acceso, true)
})
