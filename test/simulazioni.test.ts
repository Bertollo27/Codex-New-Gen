// Le simulazioni di oggi (sigillo, Plasma, note, francobolli), provate con un banco in memoria.
// Quando un'azione passa al back, la sua prova passa con lei.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { bancoInMemoria, eseguiSimulata, catalogoSimulato, type Banco } from '../client/src/simulazioni/catalogo.ts'
import '../client/src/simulazioni/indice.ts'
import { idSchermate, ALBERO_BASE } from '../client/src/simulazioni/navigazione.ts'
import type { Bacheca, Preparazione, Scheda, Campagna, Disposizione, Fuoco, MondoBolle, Navigazione, Nota, Pagina, Petalo, VoceNavigazione } from '../condiviso/tipi.ts'

const nuovo = (): Banco => bancoInMemoria()
const esegui = (b: Banco, nome: string, dati: unknown) => eseguiSimulata(b, nome, dati)
const voce = (nome: string, figli: VoceNavigazione[] = [], id?: string): VoceNavigazione => ({ ...(id ? { id } : {}), nome, figli } as VoceNavigazione)

test('il primo giro è Storia, Officina, Tavolo, e le raggiere prevedono 5 giri', async () => {
  const n = await esegui(nuovo(), 'navigazione.leggi', null) as Navigazione
  assert.deepEqual(n.albero.map((v) => v.nome), ['Storia', 'Officina', 'Tavolo'])
  assert.equal(n.forma.spessori.length, 5)
  assert.equal(n.versione, 0)
})

test('gli id delle schermate di base sono unici', async () => {
  const id = idSchermate(ALBERO_BASE)
  assert.equal(new Set(id).size, id.length)
})

test('Storia è una schermata vera, vuota per ora', async () => {
  const c = nuovo()
  assert.equal((await esegui(c, 'plasma.leggi', { schermata: 'storia' }) as Disposizione).tasselli.length, 0)
  await assert.rejects(() => esegui(c, 'plasma.leggi', { schermata: 'cantina' }), /Schermata/)
})

test('una sottovoce plasmata diventa una schermata; annulla la toglie', async () => {
  const c = nuovo()
  const albero = ALBERO_BASE.map((v) => v.id === 'officina' ? { ...v, figli: [voce('Atlante', [], 'v-abc'), voce('Bestiàrio'), voce('Atlante')] } : v)
  const n = await esegui(c, 'navigazione.salva', { albero }) as Navigazione
  const figli = n.albero.find((v) => v.id === 'officina')!.figli
  assert.deepEqual(figli.map((v) => v.id), ['v-abc', 'bestiario', 'atlante'])
  assert.equal((await esegui(c, 'plasma.leggi', { schermata: 'bestiario' }) as Disposizione).versione, 0)
  await esegui(c, 'navigazione.annulla', null)
  await assert.rejects(() => esegui(c, 'plasma.leggi', { schermata: 'bestiario' }), /Schermata/)
})

test('al massimo 5 giri, e Storia, Officina, Tavolo non si tolgono', async () => {
  const c = nuovo()
  const profondo = (n: number): VoceNavigazione[] => n ? [voce(`G${n}`, profondo(n - 1))] : []
  const cinque = ALBERO_BASE.map((v) => v.id === 'tavolo' ? { ...v, figli: profondo(4) } : v)
  await esegui(c, 'navigazione.salva', { albero: cinque })
  const sei = ALBERO_BASE.map((v) => v.id === 'tavolo' ? { ...v, figli: profondo(5) } : v)
  await assert.rejects(() => esegui(c, 'navigazione.salva', { albero: sei }), /5 giri/)
  await assert.rejects(() => esegui(c, 'navigazione.salva', { albero: ALBERO_BASE.slice(1) }), /restano/)
})

test('il sigillo può uscire dallo schermo, ma non sparire', async () => {
  const n = await esegui(nuovo(), 'navigazione.salva', { forma: { sigillo: { raggio: 200, x: -120, y: -500 } } }) as Navigazione
  assert.deepEqual(n.forma.sigillo, { raggio: 200, x: -120, y: -170, attivazione: 230 })
})

test("l'area di apertura del sigillo non è mai più piccola del sigillo e si plasma", async () => {
  const c = nuovo()
  assert.equal((await esegui(c, 'navigazione.salva', { forma: { sigillo: { raggio: 100, x: 40, y: 40, attivazione: 20 } } }) as Navigazione).forma.sigillo.attivazione, 100)
  assert.equal((await esegui(c, 'navigazione.salva', { forma: { sigillo: { raggio: 100, x: 40, y: 40, attivazione: 260 } } }) as Navigazione).forma.sigillo.attivazione, 260)
  assert.equal((await esegui(c, 'navigazione.salva', { forma: { sigillo: { raggio: 100, x: 40, y: 40, attivazione: 9999 } } }) as Navigazione).forma.sigillo.attivazione, 500)
})

test('la forma si tiene dentro i limiti', async () => {
  const n = await esegui(nuovo(), 'navigazione.salva', { forma: { spessori: [10, 500, 'x'], pesoAperta: 9, da: -90, a: 0, stacco: 3 } }) as Navigazione
  assert.deepEqual(n.forma, { sigillo: { raggio: 42, x: 46, y: 46, attivazione: 72 }, spessori: [28, 120, 46, 42, 40], pesoAperta: 5, da: -30, a: 0, stacco: 3 })
})

test('una schermata nuova è vuota', async () => {
  const d = await esegui(nuovo(), 'plasma.leggi', { schermata: 'officina' }) as Disposizione
  assert.equal(d.versione, 0); assert.deepEqual(d.tasselli, [])
})

test('salvare fa una versione nuova, il server tiene i tasselli dentro la tela, annulla torna indietro', async () => {
  const c = nuovo()
  await esegui(c, 'plasma.salva', { schermata: 'officina', tasselli: [{ id: 'a', tipo: 'bottone', x: 10, y: 10, w: 10, h: 5, testo: 'Crea' }] })
  const d = await esegui(c, 'plasma.salva', { schermata: 'officina', tasselli: [{ id: 'a', tipo: 'bottone', x: 98, y: -5, w: 10, h: 5, testo: 'Crea', di_troppo: 1 }] }) as Disposizione
  assert.equal(d.versione, 2)
  assert.deepEqual(d.tasselli[0], { id: 'a', tipo: 'bottone', x: 90, y: 0, w: 10, h: 5, testo: 'Crea' })
  const u = await esegui(c, 'plasma.annulla', { schermata: 'officina' }) as Disposizione
  assert.equal(u.versione, 3); assert.equal(u.tasselli[0].x, 10)
  assert.equal((await esegui(c, 'plasma.leggi', { schermata: 'tavolo' }) as Disposizione).versione, 0)
})

test('tasselli sbagliati e azioni sconosciute si rifiutano', async () => {
  const c = nuovo()
  await assert.rejects(() => esegui(c, 'plasma.salva', { schermata: 'officina', tasselli: [{ id: 'a', tipo: 'bomba', x: 0, y: 0, w: 1, h: 1 }] }), /Tipo di tassello/)
  await assert.rejects(() => esegui(c, 'plasma.salva', { schermata: 'cantina', tasselli: [] }), /Schermata/)
  await assert.rejects(() => esegui(c, 'niente.qui', {}), /sconosciuta/)
})

test('note e richieste sui tasselli', async () => {
  const c = nuovo()
  await esegui(c, 'nota.lascia', { schermata: 'tavolo', tassello: 'a', testo: 'Più grande', tipo: 'nota' })
  const r = await esegui(c, 'nota.lascia', { schermata: 'tavolo', tassello: 'b', testo: 'Premuto', tipo: 'richiesta' }) as Nota
  await esegui(c, 'nota.fatta', { id: r.id })
  const tutte = await esegui(c, 'nota.elenco', { schermata: 'tavolo' }) as Nota[]
  assert.equal(tutte.length, 2); assert.equal(tutte[1].fatta, true)
  assert.equal((await esegui(c, 'nota.elenco', { schermata: 'tavolo', tassello: 'a' }) as Nota[]).length, 1)
  await assert.rejects(() => esegui(c, 'nota.lascia', { schermata: 'tavolo', testo: '  ' }), /vuota/)
})

test('il catalogo elenca le azioni con area e descrizione', async () => {
  const nomi = catalogoSimulato().map((a) => a.nome)
  for (const n of ['plasma.leggi', 'plasma.salva', 'plasma.annulla', 'nota.lascia', 'nota.elenco', 'nota.fatta']) assert.ok(nomi.includes(n), n)
})

test('i francobolli: elenco per area e tassello che punta a un pezzo vero', async () => {
    const c = nuovo()
  const g = await esegui(c, 'francobollo.elenco', {}) as { area: string; francobolli: { id: string; link: string }[] }[]
  assert.ok(g.length > 3 && g.every((x) => x.francobolli.length && x.francobolli.every((f) => f.link.startsWith('https://'))))
  const id = g[0].francobolli[0].id
  const d = await esegui(c, 'plasma.salva', { schermata: 'officina', tasselli: [{ id: 'f1', tipo: 'francobollo', francobollo: id, x: 10, y: 10, w: 16, h: 20 }] }) as Disposizione
  assert.equal(d.tasselli[0].francobollo, id)
  await assert.rejects(() => esegui(c, 'plasma.salva', { schermata: 'officina', tasselli: [{ id: 'f2', tipo: 'francobollo', francobollo: 'non-esiste', x: 1, y: 1, w: 5, h: 5 }] }))
})

test("l'albero di base segue lo scheletro: Storia, Officina, Tavolo con le loro pagine", async () => {
  const n = await esegui(nuovo(), 'navigazione.leggi', null) as Navigazione
  const figli = (id: string) => n.albero.find((v) => v.id === id)!.figli.map((v) => v.nome)
  assert.deepEqual(figli('storia'), ['Trama', 'Quest'])
  assert.deepEqual(figli('tavolo'), ['Mappa', 'Glifo', 'Bacheca', 'Scena', 'Scontri', 'Giocatori'])
  assert.ok(figli('officina').includes('Bacheca') && figli('officina').includes('Mappa del mondo'))
})

test('ogni pagina dice ambiente, strada e nodo; quelle non progettate lo dicono', async () => {
  const c = nuovo()
  const p = await esegui(c, 'pagina.leggi', { schermata: 'officina-atlante' }) as Pagina
  assert.deepEqual(p.percorso, ['Officina', 'Mappa del mondo', 'Atlante'])
  assert.equal(p.ambiente, 'officina'); assert.equal(p.nodo, 'pAtlante'); assert.equal(p.stato, 'da-progettare')
  for (const id of idSchermate(ALBERO_BASE)) assert.ok((await esegui(c, 'pagina.leggi', { schermata: id }) as Pagina).nodo, id)
  // una voce nuova messa da Nico è una pagina da progettare, senza nodo
  await esegui(c, 'navigazione.salva', { albero: ALBERO_BASE.map((v) => v.id === 'tavolo' ? { ...v, figli: [...v.figli, voce('Dadi', [], 'dadi')] } : v) })
  const nuova = await esegui(c, 'pagina.leggi', { schermata: 'dadi' }) as Pagina
  assert.equal(nuova.ambiente, 'tavolo'); assert.equal(nuova.nodo, undefined)
  await assert.rejects(() => esegui(c, 'pagina.leggi', { schermata: 'cantina' }), /Schermata/)
})

test("l'ingresso elenca le campagne e apre quella di prova", async () => {
  const c = nuovo()
  const tutte = await esegui(c, 'campagna.elenco', null) as Campagna[]
  assert.ok(tutte.some((x) => x.id === 'prova' && x.ruolo === 'master'))
  assert.equal((await esegui(c, 'campagna.leggi', { id: 'prova' }) as Campagna).nome, 'Campagna di prova')
  await assert.rejects(() => esegui(c, 'campagna.leggi', { id: 'nessuna' }), /sconosciuta/)
})

const cx = (ambiente: 'tavolo' | 'officina', schermata: 'mappa' | 'glifo' = 'glifo') => ({ ambiente, momento: 'esplorazione', schermata })
const ids = (p: Petalo[]) => p.map((x) => x.id.split('.')[1])

test('bolle: il mondo neutro sta in piedi (luoghi che esistono, legami fra bolle vere, tappe che sono luoghi)', async () => {
  const m = await esegui(nuovo(), 'bolle.mondo', null) as MondoBolle
  const id = new Map(m.bolle.map((b) => [b.id, b]))
  for (const b of m.bolle) if (b.dentro) assert.equal(id.get(b.dentro)?.f, 'luogo', b.id)
  for (const l of m.legami) assert.ok(id.has(l.a) && id.has(l.b) && m.tipiLegame.some((t) => t.id === l.tipo))
  for (const [q, tappe] of Object.entries(m.percorsi)) { assert.equal(id.get(q)?.f, 'quest'); for (const t of tappe) assert.equal(id.get(t)?.f, 'luogo') }
})

test('bolle: la ricetta dei petali cambia col contesto', async () => {
  const c = nuovo()
  const tav = await esegui(c, 'bolle.petali', { id: 'png-1', contesto: cx('tavolo') }) as Petalo[]
  const off = await esegui(c, 'bolle.petali', { id: 'png-1', contesto: cx('officina') }) as Petalo[]
  assert.ok(!ids(tav).includes('fare') && ids(off).includes('fare'), 'Da preparare nasce solo in Officina')
  assert.ok(ids(tav).includes('dove') && !ids(await esegui(c, 'bolle.petali', { id: 'png-1', contesto: cx('tavolo', 'mappa') }) as Petalo[]).includes('dove'), 'Dove sta solo nel Glifo')
  const dial = tav.find((p) => p.id === 'png-1.dial')!
  assert.ok(dial.voci!.length > 3 && dial.voci![0].stato === 'attiva', 'le voci attive vengono prima')
  assert.equal(dial.figli.length, dial.voci!.length)
  const luogo = await esegui(c, 'bolle.petali', { id: 'l-a1', contesto: cx('tavolo') }) as Petalo[]
  assert.deepEqual(luogo.find((p) => p.id === 'l-a1.chi')!.figli.map((f) => f.nome).sort(), ['PG 1', 'PG 2', 'PNG 1', 'PNG 2', 'Quest 1'])
})

test('bolle: scrivere e aggiungere un petalo resta (vale per Mappa e Glifo)', async () => {
  const c = nuovo()
  await esegui(c, 'bolle.scrivi', { petalo: 'png-1.leggi', campo: 't', testo: 'Scritto a mano' })
  const nuovo1 = await esegui(c, 'bolle.aggiungi', { petalo: 'png-1.sa' }) as string
  for (const schermata of ['mappa', 'glifo'] as const) {
    const p = await esegui(c, 'bolle.petali', { id: 'png-1', contesto: cx('tavolo', schermata) }) as Petalo[]
    assert.equal(p.find((x) => x.id === 'png-1.leggi')!.testo, 'Scritto a mano')
    assert.ok(p.find((x) => x.id === 'png-1.sa')!.figli.some((f) => f.id === nuovo1))
  }
  await assert.rejects(() => esegui(c, 'bolle.scrivi', { petalo: 'nessuno.leggi', testo: 'x' }), /sconosciuto/)
})

test('fuoco: uno solo, ricorda i petali aperti di ogni bolla, Esc torna indietro', async () => {
  const c = nuovo()
  let f = await esegui(c, 'fuoco.metti', { id: 'png-1' }) as Fuoco
  assert.ok(f.vicini.includes('q-1') && !f.vicini.includes('png-4'), 'vicini: i legati')
  f = await esegui(c, 'fuoco.apri', { petalo: 'png-1.dial', giro: 0 }) as Fuoco
  f = await esegui(c, 'fuoco.apri', { petalo: 'png-1.dial.v2', giro: 1 }) as Fuoco
  assert.deepEqual(f.aperti, ['png-1.dial', 'png-1.dial.v2'])
  f = await esegui(c, 'fuoco.apri', { petalo: 'png-1.dial', giro: 0 }) as Fuoco
  assert.deepEqual(f.aperti, ['png-1.dial'], 'toccare di nuovo il genitore chiude i figli')
  await esegui(c, 'fuoco.metti', { id: 'pg-1' })
  f = await esegui(c, 'fuoco.metti', { id: 'png-1' }) as Fuoco
  assert.deepEqual(f.aperti, ['png-1.dial'], 'riaprendo la bolla ritrovi il petalo')
  assert.deepEqual((await esegui(c, 'fuoco.leggi', null) as Fuoco).id, 'png-1', 'il fuoco è comune: lo legge ogni pagina')
  f = await esegui(c, 'fuoco.indietro', null) as Fuoco
  assert.deepEqual(f.aperti, [])
  f = await esegui(c, 'fuoco.indietro', null) as Fuoco
  assert.equal(f.id, null)
  await assert.rejects(() => esegui(c, 'fuoco.apri', { petalo: 'pg-1.note', giro: 0 }), /focus/)
})

test('Mappa e Glifo del Tavolo mostrano il tool a bolle e Tab passa dall\'una all\'altra', async () => {
  const c = nuovo()
  const m = await esegui(c, 'pagina.leggi', { schermata: 'tavolo-mappa' }) as Pagina
  const g = await esegui(c, 'pagina.leggi', { schermata: 'tavolo-glifo' }) as Pagina
  assert.deepEqual([m.tool, m.tab, m.stato], ['bolle-mappa', 'tavolo-glifo', 'in-prova'])
  assert.deepEqual([g.tool, g.tab, g.bacheca], ['bolle-glifo', 'tavolo-bacheca', 'tavolo-bacheca'])
  const b = await esegui(c, 'pagina.leggi', { schermata: 'tavolo-bacheca' }) as Pagina
  assert.deepEqual([b.tool, b.tab, b.stato], ['bacheca', 'tavolo-mappa', 'in-prova'])
})

const tutte = (b: Bacheca) => [...b.tenute, ...b.adesso, ...b.recenti, ...b.dormienti.flatMap((m) => m.carte)].map((c) => c.id)

test('la Bacheca tiene pronta la scheda del fuoco, apre sopra di sé e ricorda la catena dei collegati', async () => {
  const c = nuovo()
  let b = await esegui(c, 'bacheca.leggi', null) as Bacheca
  assert.equal(b.pronta, null)
  assert.deepEqual(b.tenute.map((x) => x.id), ['q-1'])
  await esegui(c, 'fuoco.metti', { id: 'png-1' })
  b = await esegui(c, 'bacheca.leggi', null) as Bacheca
  assert.deepEqual([b.pronta?.id, b.pronta?.giaDentro], ['png-1', false], 'pronta in silenzio: non entra nel registro')
  assert.ok(!tutte(b).includes('png-1'))
  b = await esegui(c, 'bacheca.apri', { id: 'png-1', sezione: 'png-1.dial' }) as Bacheca
  assert.deepEqual([b.aperta, b.sezione], ['png-1', 'png-1.dial'])
  b = await esegui(c, 'bacheca.apri', { id: 'l-a2', collegato: true }) as Bacheca
  assert.deepEqual([b.aperta, b.pila], ['l-a2', 1])
  b = await esegui(c, 'bacheca.indietro', null) as Bacheca
  assert.deepEqual([b.aperta, b.pila], ['png-1', 0])
  b = await esegui(c, 'bacheca.chiudi', null) as Bacheca
  assert.equal(b.aperta, null)
  const png = [...b.adesso, ...b.recenti].find((x) => x.id === 'png-1')
  assert.equal(png?.riapre, 'png-1.dial', 'la carta riapre dove l\'avevi lasciata')
  await assert.rejects(() => esegui(c, 'bacheca.apri', { id: 'nessuno' }), /sconosciuta/)
})

test('la scheda intera ha tutte le foglie e i collegati; tieni e fissa', async () => {
  const c = nuovo()
  await esegui(c, 'bacheca.apri', { id: 'png-1' })
  const s = await esegui(c, 'bacheca.scheda', { ambiente: 'tavolo' }) as Scheda
  assert.ok(s.foglie.length > 0)
  assert.ok(s.foglie.some((f) => f.nasce) && s.foglie.every((f, i, a) => i === 0 || a[i - 1].nasce || !f.nasce), 'prima i petali di adesso, poi le altre foglie')
  assert.ok(s.collegati.length > 0)
  let b = await esegui(c, 'bacheca.tieni', { id: 'png-1' }) as Bacheca
  assert.ok(b.tenute.some((x) => x.id === 'png-1'))
  b = await esegui(c, 'bacheca.fissa', { voce: s.foglie[0].id }) as Bacheca
  assert.deepEqual(b.fissati.map((x) => x.id), [s.foglie[0].id])
  b = await esegui(c, 'bacheca.fissa', { voce: s.foglie[0].id }) as Bacheca
  assert.deepEqual(b.fissati, [])
  await assert.rejects(() => esegui(c, 'bacheca.fissa', { voce: 'png-1' }), /sconosciuta/)
})

test('la pulizia sposta e fa uscire le schede, lascia una riga e si annulla; non riordina mentre guardi', async () => {
  const c = nuovo()
  let b = await esegui(c, 'bacheca.leggi', null) as Bacheca
  const prima = tutte(b)
  await esegui(c, 'bacheca.guardo', { si: true })
  for (let i = 0; i < 6; i++) b = await esegui(c, 'bacheca.tempo', null) as Bacheca
  assert.ok(b.attesa, 'mentre guardi la pulizia aspetta')
  assert.deepEqual(tutte(b).sort(), [...prima].sort())
  b = await esegui(c, 'bacheca.guardo', { si: false }) as Bacheca
  assert.equal(b.attesa, null)
  assert.ok(b.uscite.length > 0 && b.mosse.length > 0 && b.annullabile)
  assert.ok(tutte(b).includes('q-1') && tutte(b).includes('o-1'), 'le tenute e le scritte non escono')
  b = await esegui(c, 'bacheca.annulla', null) as Bacheca
  assert.deepEqual(tutte(b).sort(), [...prima].sort())
  b = await esegui(c, 'bacheca.pulizia', { profilo: 'spento' }) as Bacheca
  assert.equal(b.profilo, 'spento')
  await assert.rejects(() => esegui(c, 'bacheca.pulizia', { profilo: 'boh' }), /sconosciuto/)
  const u = (await esegui(c, 'bacheca.fine', null) as Bacheca)
  assert.ok(u.uscite.some((x) => x.id === 'png-3'), 'a fine sessione escono quelle di passaggio')
  b = await esegui(c, 'bacheca.rimetti', { id: 'png-3' }) as Bacheca
  assert.equal(b.aperta, 'png-3')
  assert.ok(!b.uscite.some((x) => x.id === 'png-3'))
})

test('in Officina la Bacheca prepara la scaletta: cosa manca, togli, aggiungi, porta al tavolo', async () => {
  const c = nuovo()
  const pg = await esegui(c, 'pagina.leggi', { schermata: 'officina-bacheca' }) as Pagina
  assert.deepEqual([pg.tool, pg.bacheca, pg.stato], ['preparazione', 'tavolo-bacheca', 'in-prova'])
  let p = await esegui(c, 'preparazione.leggi', null) as Preparazione
  const ids = (k: string) => p.gruppi.find((g) => g.id === k)!.carte.map((x) => x.id)
  assert.deepEqual(p.gruppi.map((g) => g.nome), ['Apertura', 'Probabili', 'In arrivo', 'Di riserva'])
  assert.deepEqual(ids('apertura'), ['l-a1', 'png-1', 'png-2'], 'dove sono i PG e chi c\'è (i PG no)')
  assert.ok(ids('probabili').includes('q-1') && ids('probabili').includes('l-a2'))
  const png2 = p.gruppi[0].carte.find((x) => x.id === 'png-2')!
  assert.deepEqual(png2.manca.map((m) => m.sezione), ['png-2.leggi', 'png-2.seg'])
  assert.ok(p.pronte < p.totale)
  // completare una sezione vuota la toglie da «manca»
  await esegui(c, 'bolle.scrivi', { petalo: 'png-2.leggi', campo: 't', testo: 'Scritto in preparazione.' })
  p = await esegui(c, 'preparazione.leggi', null) as Preparazione
  assert.deepEqual(p.gruppi[0].carte.find((x) => x.id === 'png-2')!.manca.map((m) => m.sezione), ['png-2.seg'])
  // la scheda si apre in Officina senza entrare nel registro del Tavolo
  const prima = tutte(await esegui(c, 'bacheca.leggi', null) as Bacheca)
  await esegui(c, 'bacheca.apri', { id: 'png-3', sezione: 'png-3.sa', ambiente: 'officina' })
  p = await esegui(c, 'preparazione.leggi', null) as Preparazione
  assert.deepEqual([p.aperta, p.sezione], ['png-3', 'png-3.sa'])
  const s = await esegui(c, 'bacheca.scheda', { ambiente: 'officina' }) as Scheda
  assert.equal(s.tenuta, null)
  assert.ok(s.foglie.find((f) => f.id === 'png-3.fare')?.nasce, 'in Officina nasce «Da preparare»')
  let b = await esegui(c, 'bacheca.leggi', null) as Bacheca
  assert.equal(b.aperta, null)
  assert.deepEqual(tutte(b), prima)
  await esegui(c, 'bacheca.chiudi', { ambiente: 'officina' })
  // togli e aggiungi
  p = await esegui(c, 'preparazione.togli', { id: 'png-2' }) as Preparazione
  assert.ok(!ids('apertura').includes('png-2') && p.fuori.some((x) => x.id === 'png-2'))
  p = await esegui(c, 'preparazione.aggiungi', { id: 'png-3' }) as Preparazione
  assert.deepEqual(ids('riserva'), ['png-3'])
  await assert.rejects(() => esegui(c, 'preparazione.aggiungi', { id: 'pg-1' }), /PG/)
  // porta al tavolo: Probabili tenute, Apertura in Adesso, tutto annullabile
  b = await esegui(c, 'preparazione.porta', null) as Bacheca
  assert.ok(ids('probabili').every((id) => b.tenute.some((x) => x.id === id)))
  assert.ok(b.adesso.some((x) => x.id === 'png-1'))
  assert.ok(b.annullabile && /scaletta/.test(b.mosse[0]))
})
