// Le simulazioni dell'editor del suono (specs/008-editor-suono), provate con un banco in memoria.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { bancoInMemoria, eseguiSimulata, type Banco } from '../client/src/simulazioni/catalogo.ts'
import '../client/src/simulazioni/indice.ts'
import type { FasePassaggio, RisultatoRicerca, Suono } from '../condiviso/tipi.ts'

const fai = (b: Banco, nome: string, dati?: unknown) => eseguiSimulata(b, nome, dati ?? null) as Promise<Suono>
const risultato = (id: string, titolo: string, licenza = 'CC0'): RisultatoRicerca => ({
  id, titolo, autore: 'Qualcuno', licenza: licenza as RisultatoRicerca['licenza'], urlLicenza: 'https://creativecommons.org/', fonte: 'https://esempio/x',
  anteprima: 'https://esempio/x.mp3', tag: [], credito: '', connessione: 'freesound', servizio: 'freesound',
})

test('la libreria parte con gli strumenti senza campioni: tutte le note sono buchi', async () => {
  const s = await fai(bancoInMemoria(), 'suono.leggi')
  const violino = s.strumenti.find((x) => x.nome === 'Violino')!
  assert.equal(violino.codice, 'st_0001')
  assert.ok(violino.copertura.every((n) => n.stato === 'buco'))
  assert.equal(violino.copertura[0].nome, 'Sol3')
})

test('un campione si aggiunge allo strumento scelto, in revisione, con la nota letta dal titolo e il credito', async () => {
  const b = bancoInMemoria()
  const s = await fai(b, 'suono.strumento.aggiungi', { strumento: 'st_0001', risultato: risultato('1', 'violin_A4_mf', 'CC BY 4.0') })
  const v = s.strumenti[0]
  assert.equal(v.pezzi[0].nota, 69)
  assert.equal(v.pezzi[0].revisione.stato, 'in revisione')
  // copertura: vero sulla nota, trasportato fino a 3 semitoni, poi buco
  const per = (n: number) => v.copertura.find((x) => x.nota === n)!
  assert.equal(per(69).stato, 'vero'); assert.equal(per(72).stato, 'trasp'); assert.equal(per(72).semitoni, 3); assert.equal(per(73).stato, 'buco')
  assert.deepEqual(s.crediti.map((c) => [c.nome, c.licenza]), [['Violino La4', 'CC BY 4.0']])
  await assert.rejects(() => fai(b, 'suono.strumento.aggiungi', { strumento: 'st_0001', risultato: risultato('1', 'violin_A4_mf') }), /già/)
})

test('licenze fuori dalla regola e note che non si capiscono vengono rifiutate', async () => {
  const b = bancoInMemoria()
  await assert.rejects(() => fai(b, 'suono.strumento.aggiungi', { strumento: 'st_0001', risultato: risultato('2', 'violin A4', 'CC BY-NC') }), /Licenza/)
  await assert.rejects(() => fai(b, 'suono.strumento.aggiungi', { strumento: 'st_0001', risultato: risultato('3', 'violino lungo') }), /nota/)
  const s = await fai(b, 'suono.strumento.aggiungi', { strumento: 'st_0001', risultato: risultato('3', 'violino lungo'), nota: 60 })
  assert.equal(s.strumenti[0].pezzi[0].nome, 'Do4')
})

test('revisione: al decimo voto decide la maggioranza, 5 a 5 è pareggio e decide il master', async () => {
  const b = bancoInMemoria()
  await fai(b, 'suono.strumento.aggiungi', { strumento: 'st_0001', risultato: risultato('9', 'violino lungo'), nota: 69 })
  for (let i = 0; i < 5; i++) await fai(b, 'revisione.vota', { codice: 'p_0001', voto: 'si' })
  for (let i = 0; i < 4; i++) await fai(b, 'revisione.vota', { codice: 'p_0001', voto: 'no', motivo: 'troppo forte' })
  let s = await fai(b, 'revisione.vota', { codice: 'p_0001', voto: 'no', motivo: 'timbro sbagliato' })
  assert.equal(s.strumenti[0].pezzi[0].revisione.stato, 'pareggio')
  assert.equal(s.strumenti[0].pezzi[0].revisione.motivi.length, 5)
  await assert.rejects(() => fai(b, 'revisione.vota', { codice: 'p_0001', voto: 'si' }), /Pareggio/)
  s = await fai(b, 'revisione.decidi', { codice: 'p_0001', esito: 'bocciato' })
  assert.equal(s.strumenti[0].pezzi[0].revisione.stato, 'bocciato')
  assert.equal(s.crediti.length, 0, 'un asset bocciato esce dai crediti')
})

test('il direttore attacca lo spartito più vicino e non cambia prima delle sezioni minime', async () => {
  const b = bancoInMemoria()
  let s = await fai(b, 'suono.direttore.ascolta', { tag: ['taverna'], battute: 8 })
  assert.equal(s.direttore.spartito, 'sp_0001')
  s = await fai(b, 'suono.direttore.ascolta', { tag: ['cripta', 'mistero'], battute: 8 })
  assert.equal(s.direttore.spartito, 'sp_0001', 'il discreto aspetta più sezioni')
  assert.ok(s.direttore.registro.some((r) => !r.fatto && /sezioni/.test(r.perche)))
  s = await fai(b, 'suono.direttore.ascolta', { tag: ['cripta', 'mistero'], battute: 32 })
  assert.equal(s.direttore.spartito, 'sp_0003')
})

test('uno strappo della scena cambia subito, e il profilo regola le soglie', async () => {
  const b = bancoInMemoria()
  await fai(b, 'suono.direttore.ascolta', { tag: ['foresta'], battute: 8 })
  let s = await fai(b, 'suono.direttore.ascolta', { tag: ['foresta', 'inizio scontro'], battute: 1 })
  assert.equal(s.direttore.spartito, 'sp_0004')
  s = await fai(b, 'suono.direttore.imposta', { profilo: 'teatrale' })
  assert.deepEqual(s.direttore.manopole, { pazienza: 25, sensibilita: 80, fantasia: 75, rispetto: 45 })
  s = await fai(b, 'suono.direttore.imposta', { manopole: { pazienza: 100 } })
  assert.equal(s.direttore.profilo, 'mio')
  assert.equal(s.direttore.dettagli[0].valore, '4')
})

test('un momento clou con il suo brano dà le quattro fasi del passaggio', async () => {
  const b = bancoInMemoria()
  await fai(b, 'suono.brano.aggiungi', { risultato: risultato('b1', 'Marcia del re', 'Pubblico dominio'), tonalita: 'Mi bemolle maggiore', tempo: 100, battute: 48, attacco: { intensita: 80, battute: 2 }, coda: { intensita: 30, battute: 4 } })
  const s = await fai(b, 'suono.momento.salva', { momento: { nome: 'Incoronazione', brano: 'b_0001', specificita: 'nodo', a: 'Il re entra', quando: 'il nodo scatta', subito: false } })
  assert.equal(s.momenti[0].codice, 'm_0001')
  const f = await eseguiSimulata(b, 'suono.momento.passaggio', { codice: 'm_0001' }) as FasePassaggio[]
  assert.deepEqual(f.map((x) => x.fase), ['avvicinamento', 'attacco', 'brano', 'rientro'])
  assert.equal(f[0].battute, 7, 'Rispetto 85 del discreto: 7 battute di avvicinamento')
  assert.equal(f[0].a, 80); assert.equal(f[3].da, 30)
})

test('carte sonore: la più generale prima, distanza in metri con la base di 6 m', async () => {
  const b = bancoInMemoria()
  // l'effetto è un asset della libreria vera «effetti-sonori»
  await fai(b, 'suono.carta.salva', { carta: { quando: 'passo', effetto: 'es-AB12', specificita: 'scheda', a: 'Taverna', volume: 60 } })
  const s = await fai(b, 'suono.carta.salva', { carta: { quando: 'passo', effetto: 'es-AB12', specificita: 'gioco' } })
  assert.deepEqual(s.carte.map((c) => c.specificita), ['gioco', 'scheda'])
  assert.equal(s.carte[1].distanza, 6)
  await assert.rejects(() => fai(b, 'suono.carta.salva', { carta: { quando: 'passo', effetto: 's_0099', specificita: 'gioco' } }), /Effetto/)
})

test('spartiti: i ruoli vogliono strumenti della libreria', async () => {
  const b = bancoInMemoria()
  await assert.rejects(() => fai(b, 'suono.spartito.salva', { spartito: { nome: 'X', tonalita: 'La minore', sezioni: [{ nome: 'A' }], ruoli: [{ ruolo: 'melodia', strumenti: ['st_9999'] }] } }), /strumenti/)
  const s = await fai(b, 'suono.spartito.salva', { spartito: { nome: 'Nebbia', tonalita: 'La minore', tempo: 70, sezioni: [{ nome: 'A', energia: 30 }], ruoli: [{ ruolo: 'melodia', strumenti: ['st_0005'] }], clima: { umore: [20, -40], tensione: [10, 50], colori: ['arcano', 'viola'] } } })
  const n = s.spartiti.at(-1)!
  assert.equal(n.codice, 'sp_0006'); assert.deepEqual(n.clima.umore, [-40, 20]); assert.deepEqual(n.clima.colori, ['arcano'])
})

test('il test dello strumento è lo stesso brano per tutti, spostato nell\'estensione, coi buchi contati', async () => {
  const b = bancoInMemoria()
  let s = await fai(b, 'suono.leggi')
  const violino = s.strumenti[0]
  const prova = async (codice: string) => await eseguiSimulata(b, 'suono.strumento.prova', { strumento: codice }) as import('../condiviso/tipi.ts').ProvaStrumento
  // senza campioni: tutte le note sono buchi, ma il brano c'è ed è dentro l'estensione
  const vuoto = await prova(violino.codice)
  assert.ok(vuoto.note.length > 40)
  assert.equal(vuoto.buchi, vuoto.note.length)
  assert.ok(vuoto.note.every((n) => n.nota >= violino.estensione[0] && n.nota <= violino.estensione[1]))
  assert.deepEqual([...new Set(vuoto.note.map((n) => n.parte))], ['Scala lenta', 'Note lunghe piano e forte', 'Staccato', 'Frase cantabile'])
  // un campione sul Do: la tonica suona, le note vicine spostate dal campione, le lontane restano buchi
  const tonica = vuoto.note[0].nota
  s = await fai(b, 'suono.strumento.aggiungi', { strumento: violino.codice, nota: tonica, risultato: risultato('do', 'violin C') })
  const p = await prova(violino.codice)
  assert.equal(p.note[0].anteprima, 'https://esempio/x.mp3'); assert.equal(p.note[0].semitoni, 0)
  assert.equal(p.note[1].semitoni, 2)
  assert.ok(p.buchi > 0 && p.buchi < p.note.length)
  assert.deepEqual(p.note.slice(-2).map((n) => [n.parte, n.nota]), [['Estremi', tonica - 3], ['Estremi', tonica + 3]])
  // forte e piano sulle note lunghe, tempi crescenti
  const lunghe = p.note.filter((n) => n.parte === 'Note lunghe piano e forte')
  assert.deepEqual(lunghe.map((n) => n.forza), [0.25, 0.95, 0.25, 0.95, 0.25, 0.95])
  assert.ok(p.note.every((n, i) => i === 0 || n.inizio >= p.note[i - 1].inizio))
  // le percussioni fanno i colpi
  const timpani = s.strumenti.find((x) => x.famiglia === 'percussioni')!
  assert.equal((await prova(timpani.codice)).note[0].parte, 'Colpi')
})

// ---------- il suono adesso: la schermata Musica della pulsantiera (specs/013-suono-telecomando) ----------
type Adesso = import('../moduli/suono/forme/adesso.ts').SuonoAdesso
const ora = (b: Banco, nome: string, dati?: unknown) => eseguiSimulata(b, nome, dati ?? null) as Promise<Adesso>

test('suono adesso: la Mano sposta il clima con la sua durata, «tienilo» lo fa programma, ↺ torna al programma', async () => {
  const b = bancoInMemoria()
  let s = await ora(b, 'suono.adesso.leggi')
  assert.equal(s.origine, 'programma'); assert.equal(s.suona.strato, 'orchestra')
  s = await ora(b, 'suono.adesso.clima', { tensione: 250 })
  assert.equal(s.clima.tensione, 100); assert.equal(s.origine, 'mano'); assert.deepEqual(s.mano, { durata: 'fine-scena' })
  s = await ora(b, 'suono.adesso.mano', { durata: 'solo-ora' })
  assert.equal(s.mano?.durata, 'solo-ora')
  s = await ora(b, 'suono.adesso.ritorna')
  assert.equal(s.clima.tensione, s.programma.tensione); assert.equal(s.origine, 'programma'); assert.equal(s.mano, null)
  await assert.rejects(() => ora(b, 'suono.adesso.mano', { durata: 'fine-scena' }), /ritocco/)
  await ora(b, 'suono.adesso.clima', { umore: -40 })
  s = await ora(b, 'suono.adesso.mano', { durata: 'tienilo' })
  assert.equal(s.programma.umore, -40); assert.equal(s.origine, 'programma')
})

test('suono adesso: il momento pronto parte, rientra o si rimanda; il silenzio tace tutto', async () => {
  const b = bancoInMemoria()
  let s = await ora(b, 'suono.adesso.momento', { scelta: 'fine-frase' })
  assert.equal(s.momento?.stato, 'suona'); assert.equal(s.suona.strato, 'momento')
  await assert.rejects(() => ora(b, 'suono.adesso.momento', { scelta: 'non-ora' }), /rientro/)
  s = await ora(b, 'suono.adesso.silenzio', { acceso: true })
  assert.equal(s.suona.strato, 'silenzio')
  s = await ora(b, 'suono.adesso.silenzio', { acceso: false })
  assert.equal(s.suona.strato, 'momento')
  s = await ora(b, 'suono.adesso.momento', { scelta: 'rientra' })
  assert.equal(s.momento, null); assert.equal(s.suona.strato, 'orchestra')
  await assert.rejects(() => ora(b, 'suono.adesso.momento', { scelta: 'subito' }), /Nessun momento/)
  s = await ora(b, 'suono.adesso.strato', { strato: 'effetti', livello: 33 })
  assert.equal(s.strati.effetti, 33)
  await assert.rejects(() => ora(b, 'suono.adesso.strato', { strato: 'letto', livello: 3 }), /Strato/)
})

test('tool rapidi in Officina: abbina, mood (max 2) con annulla, prova d\'ascolto, «Non va»', async () => {
  type Rapido = import('../moduli/suono/forme/adesso.ts').SuonoRapido
  const b = bancoInMemoria(), r = (nome: string, dati?: unknown) => eseguiSimulata(b, nome, dati ?? null) as Promise<Rapido>
  let s = await r('suono.rapido.leggi')
  const e = s.recenti[0].codice
  s = await r('suono.rapido.abbina', { effetto: e, dove: 'tipo', quando: 'sempre' })
  assert.match(s.fatti[0].testo, /tutte le taverna/)
  await assert.rejects(() => r('suono.rapido.abbina', { effetto: 'es-XXXX', dove: 'tipo', quando: 'sempre' }), /effetto/)
  await assert.rejects(() => r('suono.rapido.mood', { parole: ['mo_teso', 'mo_triste', 'mo_eroico'] }), /due/)
  const prima = s.mood
  s = await r('suono.rapido.mood', { parole: ['mo_teso'], colore: 'cupo' })
  assert.deepEqual(s.mood, { parole: ['mo_teso'], colore: 'cupo' })
  s = await r('suono.rapido.annulla', { id: s.fatti[0].id })
  assert.deepEqual(s.mood, prima)
  const calmo = (await r('suono.rapido.prova', { pericolo: 0 })).prova.tensione
  s = await r('suono.rapido.prova', { pericolo: 100, meteo: 'temporale' })
  assert.ok(s.prova.tensione > calmo)
  s = await r('suono.rapido.nonva', { cosa: 'Folla in taverna', motivo: 'troppo forte' })
  assert.equal(s.fatti[0].tool, 'nonva')
})
