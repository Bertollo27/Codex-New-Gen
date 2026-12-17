// Le simulazioni di oggi (sigillo, note, pagine, bolle, bacheche), provate con un banco in memoria.
// Quando un'azione passa al back, la sua prova passa con lei.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { bancoInMemoria, eseguiSimulata, catalogoSimulato, type Banco } from '../client/src/simulazioni/catalogo.ts'
import '../client/src/simulazioni/indice.ts'
import { idSchermate, ALBERO_BASE } from '../client/src/simulazioni/navigazione.ts'
import type { Bacheca, Preparazione, Scheda, Campagna, Fuoco, MondoBolle, Navigazione, Nota, Pagina, Petalo, VoceNavigazione } from '../condiviso/tipi.ts'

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

test('Storia è una schermata vera; una schermata fuori dall\'albero si rifiuta', async () => {
  const c = nuovo()
  assert.deepEqual(await esegui(c, 'nota.elenco', { schermata: 'storia' }), [])
  await assert.rejects(() => esegui(c, 'nota.elenco', { schermata: 'cantina' }), /Schermata/)
})

// albero e forma salvati quando c'era Plasma (fino al 16/12/2026) restano validi e si leggono
const conNavigazione = async (versione: unknown) => { const c = nuovo(); await c.scrivi('navigazione', [versione]); return c }

test("un albero salvato con una voce in più dà una schermata in più", async () => {
  const albero = ALBERO_BASE.map((v) => v.id === 'officina' ? { ...v, figli: [...v.figli, voce('Bestiario', [], 'bestiario')] } : v)
  const c = await conNavigazione({ albero, forma: {} })
  assert.equal((await esegui(c, 'navigazione.leggi', null) as Navigazione).versione, 1)
  assert.deepEqual(await esegui(c, 'nota.elenco', { schermata: 'bestiario' }), [])
})

test('il sigillo salvato può uscire dallo schermo, ma non sparire', async () => {
  const c = await conNavigazione({ albero: ALBERO_BASE, forma: { sigillo: { raggio: 200, x: -120, y: -500 } } })
  assert.deepEqual((await esegui(c, 'navigazione.leggi', null) as Navigazione).forma.sigillo, { raggio: 200, x: -120, y: -170, attivazione: 230 })
})

test('la forma salvata si tiene dentro i limiti', async () => {
  const c = await conNavigazione({ albero: ALBERO_BASE, forma: { spessori: [10, 500, 'x'], pesoAperta: 9, da: -90, a: 0, stacco: 3, sigillo: { raggio: 100, x: 40, y: 40, attivazione: 9999 } } })
  assert.deepEqual((await esegui(c, 'navigazione.leggi', null) as Navigazione).forma, { sigillo: { raggio: 100, x: 40, y: 40, attivazione: 500 }, spessori: [28, 120, 46, 42, 40], pesoAperta: 5, da: -30, a: 0, stacco: 3 })
})

test('note e chat sulla pagina; le azioni sconosciute si rifiutano', async () => {
  const c = nuovo()
  await esegui(c, 'nota.lascia', { schermata: 'tavolo', testo: 'Più grande', tipo: 'nota' })
  const r = await esegui(c, 'nota.lascia', { schermata: 'tavolo', testo: 'Perché si chiude?', tipo: 'chat' }) as Nota
  await esegui(c, 'nota.fatta', { id: r.id })
  const tutte = await esegui(c, 'nota.elenco', { schermata: 'tavolo' }) as Nota[]
  assert.equal(tutte.length, 2); assert.equal(tutte[1].fatta, true); assert.equal(tutte[0].tassello, null)
  assert.equal((await esegui(c, 'nota.elenco', { schermata: 'officina' }) as Nota[]).length, 0)
  await assert.rejects(() => esegui(c, 'nota.lascia', { schermata: 'tavolo', testo: '  ' }), /vuota/)
  await assert.rejects(() => esegui(c, 'niente.qui', {}), /sconosciuta/)
})

test('il catalogo elenca le azioni con area e descrizione; Plasma e francobolli non ci sono più', async () => {
  const nomi = catalogoSimulato().map((a) => a.nome)
  for (const n of ['navigazione.leggi', 'nota.lascia', 'nota.elenco', 'nota.fatta']) assert.ok(nomi.includes(n), n)
  assert.ok(!nomi.some((n) => n.startsWith('plasma.') || n.startsWith('francobollo.') || n === 'navigazione.salva'))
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
  await c.scrivi('navigazione', [{ albero: ALBERO_BASE.map((v) => v.id === 'tavolo' ? { ...v, figli: [...v.figli, voce('Dadi', [], 'dadi')] } : v), forma: {} }])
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

test('i giocatori al tavolo: il blocco porta l\'entità che aspetta il master', async () => {
  const g = await esegui(nuovo(), 'tavolo.giocatori', null) as { pg: string | null; connessione: string; richieste: { tipo: string; entita?: string }[] }[]
  assert.ok(g.some((x) => x.connessione === 'collegato'))
  const blocchi = g.flatMap((x) => x.richieste).filter((r) => r.tipo === 'blocco')
  assert.ok(blocchi.length && blocchi.every((r) => r.entita))
})

// ---------- editor di zone delle BM unificate (distretto Mappe, cantiere Zona; Nico 16/12/2026) ----------
import type { ProgettoBM, PiantaBM } from '../condiviso/tipi.ts'

test('il progetto di prova nasce pieno: zone, strade, edifici, natura, il fiume e le mura con torri e porte', async () => {
  const p = await esegui(nuovo(), 'mappe.progetto.leggi', null) as ProgettoBM; assert.ok(p.zone.length >= 8 && p.edifici.length > 40 && p.natura.length > 200); assert.equal(p.acque[0].origine, 'atlante')
  assert.ok(p.strade.find((s) => s.tipo === 'maestra')!.ponti.length >= 1, 'la maestra passa il fiume su un ponte')
  const m = p.muri[0]; assert.ok(m.torri.length > 5 && m.porte.length >= 2 && m.porte.every((q) => q.tipo === 'porta fortificata'))
})

test('una zona dentro un\'altra diventa sotto-zona; Annulla torna indietro', async () => {
  const c = nuovo(), pts = [[120, 130], [160, 130], [160, 170], [120, 170]]; const t = await esegui(c, 'mappe.zona.tipi', { punti: pts }) as { nomePadre: string; tipi: string[] }
  assert.equal(t.nomePadre, 'Borgo del Guado'); assert.ok(t.tipi.includes('mercato') && !t.tipi.includes('bosco'))
  await assert.rejects(() => esegui(c, 'mappe.zona.crea', { punti: pts, tipo: 'bosco' }), /non ammesso/); const p = await esegui(c, 'mappe.zona.crea', { punti: pts, tipo: 'mercato' }) as ProgettoBM
  const z = p.zone.find((q) => q.tipo === 'mercato')!; assert.ok(z.padre && z.edifici > 5); const q = await esegui(c, 'mappe.progetto.annulla', null) as ProgettoBM
  assert.equal(q.zone.some((x) => x.tipo === 'mercato'), false)
})

test('le voci della zona ereditano, si cambiano qui e tornano; un edificio toccato diventa del master e Rigenera non lo tocca', async () => {
  const c = nuovo(), p = await esegui(c, 'mappe.progetto.leggi', null) as ProgettoBM; const alto = p.zone.find((z) => z.tipo === 'alto')!
  assert.equal(alto.ceto, 'ricco'); assert.equal(alto.fonteCeto, 'tipo'); let q = await esegui(c, 'mappe.zona.modifica', { id: alto.id, voce: 'dens', valore: 1 }) as ProgettoBM
  assert.equal(q.zone.find((z) => z.id === alto.id)!.voci.find((v) => v.voce === 'dens')!.fonte, 'qui')
  q = await esegui(c, 'mappe.zona.modifica', { id: alto.id, voce: 'dens', valore: null }) as ProgettoBM
  assert.equal(q.zone.find((z) => z.id === alto.id)!.voci.find((v) => v.voce === 'dens')!.fonte, 'tipo'); const e = q.edifici.find((x) => x.zona === alto.id)!
  q = await esegui(c, 'mappe.edificio.modifica', { id: e.id, piani: 4, sotterranei: 2 }) as ProgettoBM; assert.equal(q.edifici.find((x) => x.id === e.id)!.origine, 'tuo')
  q = await esegui(c, 'mappe.progetto.rigenera', { zona: alto.id }) as ProgettoBM; assert.equal(q.edifici.find((x) => x.id === e.id)!.piani, 4)
  const pi = await esegui(c, 'mappe.edificio.pianta', { id: e.id, livello: 'Sotterraneo 2' }) as PiantaBM
  assert.deepEqual(pi.livelli.slice(0, 4), ['Piano 3 (ultimo)', 'Piano 2', 'Piano 1', 'Piano terra'])
  assert.ok(pi.impronta && pi.larghezza > q.edifici.find((x) => x.id === e.id)!.fronte, 'il secondo sotterraneo va oltre l\'impronta')
})

test('acque dipinte e mura disegnate: niente case sull\'acqua né sui muri, porte dove passano le strade', async () => {
  const c = nuovo(), lago = [[130, 200], [180, 196], [184, 236], [132, 240]]; let p = await esegui(c, 'mappe.acqua.disegna', { tipo: 'lago', punti: lago }) as ProgettoBM
  assert.equal(p.edifici.some((e) => e.x > 135 && e.x < 178 && e.y > 202 && e.y < 234), false)
  p = await esegui(c, 'mappe.muro.disegna', { punti: [[330, 100], [330, 200]], materiale: 'palizzata' }) as ProgettoBM; const m = p.muri.at(-1)!
  assert.equal(m.materiale, 'palizzata'); assert.ok(m.porte.some((q) => q.strada === 's-maestra'))
  p = await esegui(c, 'mappe.muro.porta', { muro: m.id, punto: [330, 120], tipo: 'postierla' }) as ProgettoBM; assert.ok(p.muri.at(-1)!.porte.some((q) => q.tipo === 'postierla' && q.origine === 'tuo'))
  await assert.rejects(() => esegui(c, 'mappe.strada.togli', { id: 's-maestra' }), /Atlante/)
})

test("un'isola di quest si posa con i suoi raccordi e si toglie", async () => {
  const c = nuovo(); let p = await esegui(c, 'mappe.isola.posa', { preset: 'q-locanda', x: 200, y: 250 }) as ProgettoBM; const is = p.isole.find((i) => i.posata)!
  assert.equal(p.strade.filter((s) => s.isola === is.id).length, 2); p = await esegui(c, 'mappe.isola.togli', { id: is.id }) as ProgettoBM; assert.equal(p.strade.some((s) => s.isola), false)
})

test('la piantina casuale di ottobre: stanze, porte, ingresso e finestre; le stanze si personalizzano e la pianta si rifà', async () => {
  const c = nuovo(), p = await esegui(c, 'mappe.progetto.leggi', null) as ProgettoBM; const e = p.edifici.find((x) => x.funzione === 'locanda') ?? p.edifici.find((x) => x.fronte * x.profondita > 90)!
  let pi = await esegui(c, 'mappe.edificio.pianta', { id: e.id }) as PiantaBM; assert.ok(pi.stanze.length >= 2 && pi.muri.length > 0)
  assert.equal(pi.aperture.filter((a) => a.tipo === 'ingresso').length, 1, 'un ingresso dalla strada'); assert.ok(pi.aperture.some((a) => a.tipo === 'finestra'))
  pi = await esegui(c, 'mappe.stanza.modifica', { id: e.id, livello: 'Piano terra', stanza: 0, tipo: 'Biblioteca', pavimento: 'nobile' }) as PiantaBM
  assert.equal(pi.stanze[0].nome, 'Biblioteca'); assert.equal(pi.stanze[0].pavimento, 'nobile'); assert.equal(pi.stanze[0].tua, true)
  const prima = JSON.stringify(pi.stanze.map((s) => [s.x, s.y, s.w, s.h])); pi = await esegui(c, 'mappe.pianta.rifai', { id: e.id, livello: 'Piano terra' }) as PiantaBM
  assert.equal(pi.stanze.some((s) => s.tua), false); assert.notEqual(JSON.stringify(pi.stanze.map((s) => [s.x, s.y, s.w, s.h])), prima)
  await esegui(c, 'mappe.edificio.modifica', { id: e.id, condizione: 'diroccato' }); pi = await esegui(c, 'mappe.edificio.pianta', { id: e.id }) as PiantaBM; assert.equal(pi.condizione, 'diroccato')
})

import type { LuogoBM } from '../condiviso/luogo.ts' // editor del Luogo (demo approvata da Nico il 17/12/2026)
const luogo = (c: Banco, nome: string, dati?: unknown) => esegui(c, nome, dati ?? null) as Promise<LuogoBM>, el = (L: LuogoBM, id: string) => L.elementi.find((e) => e.id === id)!

test("luogo: tre piani, quattro blocchi, richieste; porta al muro, scala col suo arrivo, stanza senza ingresso, Annulla", async () => {
  const c = nuovo(); let L = await luogo(c, 'mappe.luogo.leggi')
  assert.deepEqual([L.piani.map((p) => p.id), L.blocchi.map((b) => b.id), L.blocchi[0].stato, L.metriCasella], [['primo', 'terra', 'cantina'], ['pianta', 'arredo', 'resa', 'aggancio'], 'ok', 1.5])
  assert.deepEqual(L.richieste.map((r) => r.stato), ['posata', 'posare', 'incongrua', 'dubbio'])
  L = await luogo(c, 'mappe.luogo.crea', { cosa: 'porta', piano: 'terra', x: 10.2, y: 8.8 }); const p = el(L, L.nuovi![0])
  assert.deepEqual([p.x, p.y, p.ang], [10, 9, 0]); await assert.rejects(() => esegui(c, 'mappe.luogo.crea', { cosa: 'porta', piano: 'terra', x: 19.6, y: 14.6 }), /muro/)
  L = await luogo(c, 'mappe.luogo.crea', { cosa: 'passaggio', piano: 'terra', x: 6.3, y: 3.2, tipo: 'scala' })
  assert.deepEqual(L.nuovi!.map((id) => el(L, id).piano), ['terra', 'primo']); await assert.rejects(() => esegui(c, 'mappe.luogo.crea', { cosa: 'passaggio', piano: 'primo', x: 3, y: 3, tipo: 'scala' }), /piano sopra/)
  L = await luogo(c, 'mappe.luogo.crea', { cosa: 'stanza', piano: 'terra', x: 20.2, y: 1, w: 3, h: 3.1 }); const s = el(L, L.nuovi![0])
  assert.deepEqual(s.punti, [[20, 1], [23, 1], [23, 4], [20, 4]]); assert.ok(L.controlli.some((x) => x.id === s.id && /ingresso/.test(x.testo)) && L.blocchi[0].stato === 'manca')
  assert.ok(!(await luogo(c, 'mappe.luogo.annulla')).elementi.some((e) => e.id === s.id))
})

test('luogo: la stanza spostata porta il contenuto; ruota, duplica, gruppo; arredo coi profili, Fissa e ↺', async () => {
  const c = nuovo(), conta = (L: LuogoBM) => L.elementi.filter((e) => e.origine === 'arredo').length
  let L = await luogo(c, 'mappe.luogo.sposta', { ids: ['s-sala'], dx: 0, dy: -.5 })
  assert.deepEqual([el(L, 'o-banc').y, el(L, 'n1').y, el(L, 'f1').y], [7, 4.5, .5])
  assert.equal(el(await luogo(c, 'mappe.luogo.ruota', { ids: ['o-banc'] }), 'o-banc').rot, 90)
  L = await luogo(c, 'mappe.luogo.duplica', { ids: ['l1'] }); L = await luogo(c, 'mappe.luogo.raggruppa', { ids: ['l1', L.nuovi![0]] })
  const g = el(L, 'l1').gruppo; assert.ok(g); assert.ok(!(await luogo(c, 'mappe.luogo.togli', { ids: ['l1'] })).elementi.some((e) => e.gruppo === g), 'il gruppo si toglie intero')
  const comune = conta(L); L = await luogo(c, 'mappe.luogo.imposta', { arredo: 0 })
  assert.ok(conta(L) < comune && L.impostazioni.livelli.arredo === 'campagna')
  L = await luogo(c, 'mappe.luogo.fissa', { stanza: 's-cuc', fissa: true }); const cucina = L.elementi.filter((e) => e.stanza === 's-cuc')
  assert.ok(cucina.length && cucina.every((e) => e.mano && !e.auto))
  assert.equal((await luogo(c, 'mappe.luogo.imposta', { arredo: 2 })).elementi.filter((e) => e.stanza === 's-cuc').length, cucina.length, 'la stanza fissata non cambia')
  assert.ok(!(await luogo(c, 'mappe.luogo.torna', { id: cucina[0].id })).elementi.some((e) => e.id === cucina[0].id))
})

test('luogo: richieste delle quest (posa, dove, correggi; mai fuso), modelli, piani, stile, resa e aggancio', async () => {
  const c = nuovo(); let L = await luogo(c, 'mappe.luogo.crea', { cosa: 'oggetto', piano: 'primo', x: 3, y: 3, richiesta: 'r2' }); const cassa = el(L, L.nuovi![0])
  assert.deepEqual([cassa.tipo, cassa.grado, cassa.legame, L.richieste[1].stato], ['cassa', 'stati', 'r2', 'posata'])
  await assert.rejects(() => esegui(c, 'mappe.luogo.modifica', { id: cassa.id, campi: { grado: 'fuso' } }), /storia/)
  L = await luogo(c, 'mappe.luogo.richiesta.correggi', { id: 'r3' }); assert.deepEqual([el(L, 'p6').tipo, L.richieste[2].stato], ['chiave', 'posata'])
  assert.equal((await luogo(c, 'mappe.luogo.richiesta.dove', { id: 'r4', stanza: 's-c3' })).richieste[3].stato, 'posare')
  L = await luogo(c, 'mappe.luogo.modello', { modello: 'Cripta' }); assert.deepEqual([L.piani.map((p) => p.nome), L.blocchi[0].stato], [['Piano terra', 'Cripta'], 'ok'])
  L = await luogo(c, 'mappe.luogo.piano', { dove: 'su' }); assert.equal(L.piani[0].id, L.nuovi![0])
  assert.equal((await luogo(c, 'mappe.luogo.imposta', { stile: 'ricco' })).elementi.find((e) => e.cosa === 'stanza')!.pavimento, 'pietra')
  assert.equal((await luogo(c, 'mappe.luogo.componi')).blocchi[2].stato, 'ok');   await luogo(c, 'mappe.luogo.aggancio.proponi'); assert.equal((await luogo(c, 'mappe.luogo.aggancio', { rot: 90 })).blocchi[3].testo, '✓ lotto L2'); await assert.rejects(() => esegui(c, 'mappe.luogo.aggancio', { rot: 45 }), /90°/)
})

import type { DungeonBM } from '../client/src/dungeon/forme.ts' // sezione Dungeon dell'editor delle BM unificate (cantiere Zona, F19-F22; Nico 17/12/2026)
const dg = (c: Banco, nome: string, dati?: unknown) => esegui(c, 'mappe.dungeon.' + nome, dati ?? null) as Promise<DungeonBM>, unito = (d: DungeonBM, a: number, b: number) => d.passaggi.find((g) => (g.a === a && g.b === b) || (g.a === b && g.b === a))

test('dungeon: ogni tipo nasce collegato e senza stanze sovrapposte; la scala è allineata e le richieste stanno in fondo', async () => {
  for (const tipo of ['caverna', 'tana', 'cripta', 'tempio', 'sotterraneo', 'rovine', 'fogna', 'miniera', 'labirinto']) {
    const d = await dg(nuovo(), 'imposta', { tipo }); assert.ok(d.stanze.length >= 3 && d.stanze.every((s) => s.profondita >= 0), tipo)
    for (const a of d.stanze) for (const b of d.stanze) if (a.id < b.id) assert.ok(!(a.x < b.x + b.w && b.x < a.x + a.w && a.y < b.y + b.h && b.y < a.y + a.h), `${tipo}: ${a.num}/${b.num}`)
  }
  const c = nuovo(), giu = (await dg(c, 'leggi')).stanze.find((s) => s.scala === 'giu')!, sotto = await dg(c, 'leggi', { livello: 1 }), su = sotto.stanze.find((s) => s.scala === 'su')!
  assert.deepEqual([su.x, su.y], [giu.x, giu.y]); for (const r of sotto.quest.richieste.filter((x) => x.obbligata)) assert.ok(r.ok && r.inFondo, r.nome)
})

test('dungeon: la stanza tua resta quando rigeneri, ↺ la ridà al Codex, Annulla; passaggi, voci e livelli', async () => {
  const c = nuovo(); let d = await dg(c, 'stanza.crea', { x: 2, y: 2, w: 5, h: 4 }); const mia = d.stanze.find((s) => s.tua)!
  assert.ok(d.passaggi.some((g) => g.a === mia.id || g.b === mia.id)); await assert.rejects(dg(c, 'stanza.crea', { x: 2, y: 2, w: 2, h: 2 }), /3 × 3/)
  await dg(c, 'stanza.modifica', { id: mia.id, nome: 'Tana del ladro', fun: 'tesoro' }); d = await dg(c, 'rigenera', { altro: true })
  assert.equal(d.stanze.find((s) => s.id === mia.id)?.nome, 'Tana del ladro'); d = await dg(c, 'stanza.torna', { id: mia.id }); assert.ok(!d.stanze.some((s) => s.tua))
  d = await dg(c, 'annulla'); assert.equal(d.stanze.find((s) => s.id === mia.id)?.nome, 'Tana del ladro')
  const [a, b] = d.stanze.slice(-2); if (!unito(d, a.id, b.id)) await dg(c, 'passaggio.crea', { a: a.id, b: b.id })
  d = await dg(c, 'passaggio.modifica', { a: a.id, b: b.id, porta: 'cancello', trappola: 'dardi' }); const g = unito(d, a.id, b.id)!
  assert.ok(g.porta === 'cancello' && g.trappola === 'dardi' && g.tuo); assert.ok(!unito(await dg(c, 'passaggio.togli', { a: a.id, b: b.id }), a.id, b.id))
  assert.equal((await dg(c, 'imposta', { voce: 'stanze', valore: 12 })).voci.find((v) => v.k === 'stanze')?.qui, true); d = await dg(c, 'livello.aggiungi'); assert.ok(d.livelli.length === 3 && d.livello === 2)
  d = await dg(c, 'livello.imposta', { nome: 'Le cisterne', tipo: 'fogna' }); assert.equal(d.livelli[2].tipo, 'fogna')
  d = await dg(c, 'livello.togli'); assert.equal(d.livelli.length, 2); await assert.rejects(dg(c, 'stanza.togli', { id: d.stanze.find((s) => s.radice)!.id }), /ingresso/)
})
