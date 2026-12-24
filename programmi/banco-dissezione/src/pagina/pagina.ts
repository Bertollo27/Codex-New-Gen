// LA PAGINA del Banco: disegna e chiama il programma per nome (window.banco). Nessuna logica del Banco, nessun
// salvataggio qui: lo stato vero sta nel fascicolo, la pagina lo rilegge dopo ogni azione.
import * as THREE from 'three'
import type { RigaElenco, StatoCatena } from '../forme/fascicolo.ts'
import type { Scheletro, ScheletroFoto } from '../scheletro/forme.ts'
import { daFoto } from '../scheletro/partenza.ts'
import type { PatternSalvati, PiegheSalvate, ZoneColore } from '../colore/forme.ts'
import { PannelloColore } from './colore.ts'
import { Fette } from './fette.ts'
import { prendiDallaFetta } from '../colore/fetta.ts'
import { PannelloPattern } from './pattern.ts'
import { NOMI, PannelloScheletro } from './scheletro.ts'
import { PannelloRiconoscitore } from './riconoscitore.ts'
import { PannelloScansione } from './scansione.ts'
import { PannelloBambola } from './bambola.ts'
import { SegnaAMano } from './segna.ts'
import { PannelloSpezzato } from './spezzato.ts'
import { PannelloStrati } from './strati.ts'
import { PannelloPelle } from './pelle.ts'
import type { VoceSalvata } from '../../../comune/src/forme.ts'
import { StratiColore } from './vista-colore.ts'
import type { ModelloAperto, PortaBanco, Risposta } from '../forme/pagina.ts'
import { chiama as chiamaComune } from '../../../comune/src/pagina/chiama.ts'
import { registraLavoroNonSalvato } from '../../../comune/src/pagina/chiusura.ts'
import { muoviConWasd } from '../../../comune/src/pagina/wasd.ts'
import { barraZoom } from '../../../comune/src/pagina/zoom.ts'
import { costruisciLivelli } from './livelli.ts'
import { Vista3d } from './vista3d.ts'
import { DisegnoRiferimento, type Schermata } from './disegno.ts'
import { pezziDaProposta, type PezziProposta } from '../colore/proposta.ts'
import { catenaNelSolco, CHIAVE_TAGLIO_AUTOMATICO, taglioAutomaticoAcceso } from '../colore/solco.ts'
import { decidiLati, scambiaLati } from '../colore/lati.ts'
import { misurePezzi, type CorpoRiferimento, type PezzoDaMisurare, type Xyz } from '../misure/misure.ts'
import { salda } from '../colore/superficie.ts'

declare global { interface Window { banco: PortaBanco } }
const $ = <T extends HTMLElement = HTMLElement>(id: string) => document.getElementById(id) as T
const SEGNO: Record<StatoCatena['stato'], string> = { fatto: '✓', 'da rifare': '↻', cancello: '🔒', manca: '·' }
const vista = new Vista3d($('vista'))
// WASD per spostarsi nella vista (base comune, Nico 22/12): W/S avanti e indietro, A/D di lato, Q/E giù e su, Maiusc veloce
muoviConWasd({ chiave: 'banco', camera: vista.camera.position, guardato: vista.orbita.target, aggiorna: () => vista.orbita.update() })
// zoom a barra sul lato destro della vista, insieme alla rotella (Nico 24/12)
barraZoom({ contenitore: $('vista'), chiave: 'banco', camera: vista.camera.position, guardato: vista.orbita.target, aggiorna: () => vista.orbita.update(),
  grandezza: () => { const s = vista.box.getSize(new THREE.Vector3()); return Math.max(s.x, s.y, s.z) }, ascolta: (f) => vista.ascoltaDisegno.add(f), rotella: vista.tela })
vista.orbita.enableZoom = false   // la rotella la fa la barra, a passo fisso
const fette = new Fette($('fette'), () => vista.triangoli)
const strati = new StratiColore(vista, $('vista'))
/** Le ore del fascicolo sono in tempo universale (senza «Z»): si mostrano nell'ora del PC (pc2 21/12: era un'ora indietro). */
const oraLocale = (t: string) => { const d = new Date(t + 'Z'); return isNaN(+d) ? t.replace('T', ' ') : d.toLocaleString('it', { dateStyle: 'short', timeStyle: 'short' }) }
let aperto: string | null = null
/** la fase aperta nel pannello di destra (Nico 20/12 03:54: 0 Colore si apre dopo l'import, 1 Punti) */
type Fase = 'colore' | 'punti' | 'strati' | 'riepilogo'
let fase: Fase = (localStorage.getItem('banco.fase') as Fase) || 'punti'
const disegno = new DisegnoRiferimento($('disegno'))

// LIBRERIA A SCOMPARSA (Nico 21/12: «chiudibile e apribile così non dà fastidio»): aperta all'avvio per scegliere il
// modello, si chiude da sola quando il modello si apre; il pulsante in alto la riapre
function libreria (aperta: boolean) {
  document.body.classList.toggle('senza-libreria', !aperta); $('bLibreria').setAttribute('aria-pressed', String(aperta))
}
libreria(true)
$('bLibreria').addEventListener('click', () => libreria(document.body.classList.contains('senza-libreria')))

function avvisa (testo: string, info = false) {
  const a = $('avviso'); a.textContent = testo; a.hidden = false; a.classList.toggle('info', info)
  clearTimeout(Number(a.dataset.t)); a.dataset.t = String(setTimeout(() => { a.hidden = true }, 6000))
}

/** Ogni chiamata passa da qui: se va male, Nico vede il messaggio col codice. Il segno d'attesa compare dopo 0,6 s. */
const chiama = <T>(f: () => Promise<Risposta<T>>, attesa = 'Un momento…') => { $('attesa').textContent = attesa; return chiamaComune(f, { attesa: $('attesa'), avvisa: (t) => avvisa(t) }) }

function disegnaCatena (c: StatoCatena[]) {
  $('catena').replaceChildren(...c.map((s) => {
    const li = document.createElement('li'), segno = document.createElement('span'), nome = document.createElement('span')
    segno.textContent = SEGNO[s.stato]; segno.className = s.stato.replace(' ', '-'); nome.textContent = s.nome
    li.append(segno, nome)
    if (s.stato !== 'fatto') { const n = document.createElement('small'); n.textContent = s.stato + (s.nota ? ' · ' + s.nota : ''); li.append(n) }
    return li
  }))
}

async function disegnaElenco () {
  const righe = await chiama(() => window.banco.azione<RigaElenco[]>('banco.elenco'))
  if (!righe) return
  $('elenco').replaceChildren(...righe.map((r) => {
    const li = document.createElement('li'), s = document.createElement('small')
    li.textContent = r.nome; s.textContent = ` ${r.fatte} fatte · ${oraLocale(r.aperto)}`; li.append(document.createElement('br'), s)
    li.classList.toggle('scelto', r.codice === aperto); li.title = r.codice
    li.addEventListener('click', () => void apriDallaLibreria(r.codice))
    return li
  }))
}

/** SCHEDE (Nico 21/12): un modello per scheda. Nella scheda vuota si apre qui; se è già aperto si va alla sua scheda;
 * altrimenti si apre in una scheda nuova (questa resta com'è). */
async function apriDallaLibreria (codice: string) {
  if (codice === aperto) { libreria(false); return }
  const dove = await chiama(() => window.banco.apriInScheda(codice))
  if (dove === 'qui') await mostra(() => window.banco.riapri(codice))
}

async function mostra (f: () => Promise<Risposta<ModelloAperto | null>>) {
  segna.chiudi()
  const m = await chiama(f, 'Apro il modello…')
  if (!m) return
  aperto = m.fascicolo.codice
  falliti.clear(); $('nonSalvato').hidden = true
  void window.banco.schedaModello(aperto, m.nome).then((r) => { if (r.ok && r.valore) avvisa('Questo modello è aperto anche in un\'altra scheda: lavora in una sola, sennò i salvataggi si sovrappongono.') })
  libreria(false)
  try {
    const { triangoli, altezza } = await vista.mostra(m.nome, m.contenuto)
    $('titolo').textContent = `${m.nome} · ${m.fascicolo.codice} · ${Math.round(triangoli).toLocaleString('it')} triangoli · ${altezza.toFixed(2)} m${m.nuovo ? ' · nuovo' : ''}`
  } catch (e) { avvisa(`Il modello non si riesce a mostrare: ${(e as Error).message}`) }
  ;($('bImporta') as HTMLButtonElement).disabled = false
  ;($('bScheletro') as HTMLButtonElement).disabled = false; ($('bPartiQui') as HTMLButtonElement).disabled = false; ($('bSegna') as HTMLButtonElement).disabled = false; ($('bManoS') as HTMLButtonElement).disabled = false; ($('bManoD') as HTMLButtonElement).disabled = false
  void rileggiScheletro(m.catena)
  void spezzato.aggiorna(aperto, m.catena); void stratiModello.aggiorna(aperto, m.catena); void pelle.aggiorna(aperto, m.catena)
  void bambola.carica(m.fascicolo.codice, m.catena)
  await rileggiColore(m.catena)
  if (vista.triangoli.length) scansione.apri(m.fascicolo.codice, m.catena, vista.triangoli.length / 9)
  void riconoscitore.apri(m.fascicolo.codice, m.catena)
  ;($('bRestituisci') as HTMLButtonElement).disabled = !m.fascicolo.modello
  const cosa = [m.giaDentro ? 'Era già nella libreria: il file che hai scelto è rimasto dov\'era' : '', m.importate.length ? `Analisi del cantiere entrate: ${m.importate.join(', ')}` : '']
  if (cosa.some(Boolean)) avvisa(cosa.filter(Boolean).join(' · '), true)
  disegnaCatena(m.catena); void disegnaElenco()
  void apriFase(fase)
}

const pannello = new PannelloScheletro(vista, fette, chiama, $)
pannello.suCatena = (c) => { disegnaCatena(c); void disegnaElenco(); void spezzato.aggiorna(aperto, c); void stratiModello.aggiorna(aperto, c); void pelle.aggiorna(aperto, c) }
const colore = new PannelloColore(vista, strati, chiama, $, avvisa)
colore.suCatena = pannello.suCatena
colore.margini.suCatena = pannello.suCatena
// ZONE E PEZZI: il disegno mostra le zone del corpo col loro stato; sceglierne una la inquadra sul modello
colore.suDivisa = () => void salvaLivelli()
/** Il modello a livelli accanto all'originale (Nico 21/12: la libreria apre quello quando il modello è diviso). */
async function salvaLivelli () {
  const codice = aperto; if (!codice || !vista.maglie.length) return
  const pezzi = colore.pezziPerLivelli(); if (!pezzi.length) return
  try {
    const { byte, pezzi: n } = await costruisciLivelli(vista, pezzi, codice)
    if (codice !== aperto) return
    const r = await chiama(() => window.banco.azione<{ percorso: string }>('banco.livelli', { codice, byte, pezzi: n }), 'Salvo il modello a livelli…')
    if (r) avvisa(`Modello a livelli salvato accanto all'originale (${n} pezzi): ${r.percorso}`, true)
  } catch (e) { avvisa(`Il modello a livelli non si è salvato: ${(e as Error).message}`) }
  await salvaMisure(codice, pezzi)
}

/** MISURE DEI PEZZI (specifica 023): osso per osso rispetto ai corpi della base 0; servono lo scheletro e i pezzi divisi. */
let corpiBase0: CorpoRiferimento[] | null = null
async function salvaMisure (codice: string, pezzi: (PezzoDaMisurare & { insieme?: string })[]) {
  const sk = pannello.scheletro; if (!sk || codice !== aperto) return
  try {
    corpiBase0 ??= ((await (await fetch('corpi/misure-base0.json')).json()) as { corpi: CorpoRiferimento[] }).corpi
    const punti = Object.fromEntries(Object.entries(sk.punti).map(([k, p]) => [k, p.xyz])) as Record<string, Xyz>
    // anche ogni gruppo composto intero, come un pezzo solo («gruppo: <nome>»)
    const nomi = [...new Set(pezzi.flatMap((p) => (p.insieme ? [p.insieme] : [])))]
    const interi = nomi.map((n) => { const dentro = pezzi.filter((p) => p.insieme === n), f = new Uint8Array(vista.triangoli.length / 9); for (const p of dentro) for (let t = 0; t < f.length; t++) if (p.f[t]) f[t] = 1; return { nome: 'gruppo: ' + n, f, materiale: dentro[0].materiale, ...(dentro[0].gruppo ? { gruppo: dentro[0].gruppo } : {}), tag: [...new Set(dentro.flatMap((p) => p.tag ?? []))] } })
    const m = misurePezzi(vista.triangoli, [...pezzi, ...interi], punti, corpiBase0)
    if (codice !== aperto) return
    const r = await chiama(() => window.banco.azione('banco.misure', { codice, misure: m }), 'Salvo le misure dei pezzi…')
    if (r && m.riferimento[0]) avvisa(`Misure dei pezzi salvate: il corpo di riferimento più vicino è «${m.riferimento[0].nome.replace('_', ' ')}».`, true)
  } catch (e) { avvisa(`Le misure dei pezzi non si sono salvate: ${(e as Error).message}`) }
}
colore.suCorpi = () => { if (fase === 'colore') { disegno.zone = colore.corpi(); disegno.aggiorna(pannello.scheletro, null) } }
/** SPEZZATO (Nico 24/12 14:47): nella schermata dei pezzi a sinistra c'è l'elenco dei pezzi al posto del disegno. */
function colonnaSinistra () { const pezzi = fase === 'colore' && colore.schermata === 'pezzi'; $('disegno').hidden = pezzi; $('listaPezzi').hidden = !pezzi }
colore.suSchermata = colonnaSinistra
disegno.suZona = (c) => {
  colore.scegliCorpo(c)
  const f = colore.facceCorpo(c), t = vista.triangoli; if (!f) return
  const b = new THREE.Box3(), v = new THREE.Vector3()
  for (let i = 0; i < f.length; i++) if (f[i]) for (let k = 0; k < 3; k++) b.expandByPoint(v.set(t[i * 9 + k * 3], t[i * 9 + k * 3 + 1], t[i * 9 + k * 3 + 2]))
  vista.inquadra(b.expandByScalar(0.02))
}
disegno.suZonaInPiu = (nome) => colore.aggiungiCorpo(nome)
const pattern = new PannelloPattern(colore, strati, vista, chiama, $, avvisa)
pattern.suCatena = pannello.suCatena

/** Un lavoro lungo della pagina col segno d'attesa (la prima volta i colori di un modello grande chiedono secondi). */
async function conAttesa<T> (testo: string, f: () => T): Promise<T> {
  $('attesa').textContent = testo; $('attesa').hidden = false; await new Promise((r) => setTimeout(r, 30))
  try { return f() } finally { $('attesa').hidden = true }
}

const bambola = new PannelloBambola(vista, chiama, $, avvisa)
bambola.suCatena = pannello.suCatena
// lo spezzato segue la catena: con lo scheletro ufficiale e la bambola letta il programma lo monta da solo
const spezzato = new PannelloSpezzato(vista, chiama, $, avvisa)
spezzato.rif = () => bambola.caricata
spezzato.conAttesa = conAttesa
// gli strati seguono la catena: dopo «✓ Approva il manichino» si misurano da soli
const stratiModello = new PannelloStrati(vista, chiama, $, avvisa)
stratiModello.rif = () => bambola.caricata
stratiModello.superficie = () => colore.superficie
stratiModello.conAttesa = conAttesa
stratiModello.suCatena = pannello.suCatena
const pelle = new PannelloPelle(vista, chiama, $, avvisa)
pelle.conAttesa = conAttesa
pelle.suCatena = pannello.suCatena
spezzato.suCatena = pannello.suCatena
// la bambola appena scelta cambia la catena: si ridisegna (pc2 21/12: restava «manca» finché non si riapriva)
bambola.suLetta = () => { if (aperto) void chiama(() => window.banco.azione<StatoCatena[]>('banco.catena', { codice: aperto! })).then((c) => { if (c) { disegnaCatena(c); void spezzato.aggiorna(aperto, c); void stratiModello.aggiorna(aperto, c); void pelle.aggiorna(aperto, c) } }) }
pannello.suPunti = (p) => { bambola.posa(p); disegno.aggiorna(pannello.scheletro, pannello.nomeScelto) }
pannello.suScelto = (k) => { disegno.aggiorna(pannello.scheletro, k); mostraPuntoInCorso() }
/** Il nome del punto scelto, grande e centrato in alto sulla vista, mentre si piazzano i punti (Nico 21/12 16:28). */
function mostraPuntoInCorso () {
  const b = $('puntoInCorso'), k = fase === 'punti' && pannello.attivo ? pannello.nomeScelto : null
  b.hidden = !k; if (!k) return
  const manca = pannello.sceltoMancante; b.classList.toggle('manca', manca)
  const t = document.createElement('small'); t.textContent = manca ? 'manca: clicca sul modello dove va' : 'clicca sul modello per piazzarlo · trascina la maniglia · C al centro'
  b.replaceChildren(document.createTextNode(NOMI[k] ?? k), t)
}

// IL DISEGNO DI RIFERIMENTO guida lo scheletro: scegli il punto sul disegno, piazzalo col clic sul modello
disegno.suPunto = (k) => {
  if (pannello.scheletro?.punti[k]) { pannello.scegli(k); return }
  if (!pannello.scheletro) { avvisa('Prima serve lo scheletro: «🎥 Scheletro dalle foto».'); return }
  // un punto che le foto non hanno trovato: si sceglie lo stesso e il clic sul modello lo aggiunge
  pannello.scegliMancante(k)
  avvisa(`«${NOMI[k] ?? k}» manca: clicca sul modello dove va e lo aggiungo.`, true)
}
disegno.suSchermata = (s) => apriSchermata(s)
function apriSchermata (s: Schermata) {
  const P = pannello.punti; if (!P) { disegno.aggiorna(null, null); return }
  if (s === 'manoS' || s === 'manoD') { if (!stimaMano(s === 'manoS' ? '_S' : '_D')) return }
  const nomi = DisegnoRiferimento.puntiDi(s), Q = pannello.punti!, presenti = nomi.filter((k) => Q[k])
  if (presenti.length) vista.inquadra(new THREE.Box3().setFromPoints(presenti.map((k) => new THREE.Vector3().fromArray(Q[k]))).expandByScalar(s.startsWith('mano') ? 0.03 : 0.08))
  const sk = pannello.scheletro, primo = presenti.find((k) => !sk?.punti[k].ritoccato && !sk?.punti[k].segnato) ?? presenti[0] ?? null
  pannello.scegli(primo)
}
// ↶ ANNULLA dallo storico sul disco (Nico 21/12 15:57: «l'annulla delle modifiche e non perdere il lavoro se si chiude
// di botto»): prima si salva ciò che è in sospeso, poi la voce torna alla versione di prima e si rilegge.
async function annullaVoce (voce: 'colore' | 'scheletro') { await riprendiVoce(voce, 'annulla') }
/** ↷ RIPETI (Nico 21/12 23:49: «oltre all'undo ci deve essere il redo»): torna la versione che l'ultimo annulla ha tolto. */
async function ripetiVoce (voce: 'colore' | 'scheletro') { await riprendiVoce(voce, 'ripeti') }
async function riprendiVoce (voce: 'colore' | 'scheletro', verso: 'annulla' | 'ripeti') {
  const codice = aperto; if (!codice) return
  if (voce === 'colore') await colore.salva(); else await pannello.salva()
  if (codice !== aperto) return
  const r = await chiama(() => window.banco.azione<{ restano: number; ripeti: number; catena: StatoCatena[] }>(`banco.${verso}`, { codice, voce }))
  if (!r || codice !== aperto) return
  disegnaCatena(r.catena)
  if (voce === 'colore') await rileggiColore(r.catena); else await rileggiScheletro(r.catena)
  const cosa = voce === 'colore' ? 'delle zone' : 'dei punti'
  avvisa(`${verso === 'annulla' ? 'Annullata' : 'Ripetuta'} l'ultima modifica ${cosa}: ${r.restano ? `se ne possono annullare ancora ${r.restano}` : 'non ce ne sono altre da annullare'}${r.ripeti ? `, ripetere ${r.ripeti} (↷ Ripeti, Ctrl+Y)` : ''}.`, true)
}
// ⚠ NON SALVATO: se un salvataggio fallisce l'avviso resta in alto finché lo stesso salvataggio non riesce
const falliti = new Set<string>()
function segnaSalvato (cosa: string, ok: boolean) {
  if (ok) falliti.delete(cosa); else falliti.add(cosa)
  const b = $('nonSalvato'); b.hidden = !falliti.size
  b.textContent = `⚠ Non salvato: ${[...falliti].join(', ')}. Il messaggio d'errore dice perché; finché resta qui le modifiche non sono sul disco.`
}
pannello.suSalvato = segnaSalvato; colore.suSalvato = segnaSalvato
colore.suAnnullaSalvato = () => void annullaVoce('colore')
pannello.suAnnullaSalvato = () => void annullaVoce('scheletro')
$('bAnnullaZone').addEventListener('click', () => void annullaVoce('colore'))
$('bAnnullaScheletro').addEventListener('click', () => void annullaVoce('scheletro'))
colore.suRipetiSalvato = () => void ripetiVoce('colore')
pannello.suRipetiSalvato = () => void ripetiVoce('scheletro')
$('bRipetiZone').addEventListener('click', () => colore.ripeti())
$('bRipetiScheletro').addEventListener('click', () => pannello.ripeti())

vista.suSopraModello = (xy) => { if (fase === 'punti') pannello.anteprima(xy) }
vista.suClicModello = (x, y) => {
  if (fase !== 'punti' || !pannello.nomeScelto) return
  const k = pannello.nomeScelto
  if (!pannello.piazza(x, y)) return
  // il prossimo punto della schermata ancora da guardare si sceglie da solo
  const sk = pannello.scheletro, nomi = DisegnoRiferimento.puntiDi(disegno.schermata).filter((n) => sk?.punti[n])
  const dopo = nomi.slice(nomi.indexOf(k) + 1).concat(nomi.slice(0, nomi.indexOf(k) + 1)).find((n) => n !== k && !sk!.punti[n].ritoccato && !sk!.punti[n].segnato)
  if (dopo) pannello.scegli(dopo); else disegno.aggiorna(sk, k)
}

const riconoscitore = new PannelloRiconoscitore(colore, chiama, $, avvisa, conAttesa)
riconoscitore.suCatena = pannello.suCatena
const scansione = new PannelloScansione(chiama, $)
scansione.suFatta = (c) => { disegnaCatena(c); void rileggiColore(c) }

async function apriFase (f: Fase) {
  fase = f; localStorage.setItem('banco.fase', f); segna.chiudi()
  for (const b of document.querySelectorAll<HTMLButtonElement>('#fasi [data-fase]')) b.classList.toggle('forte', b.dataset.fase === f)
  $('faseColore').hidden = f !== 'colore'; $('fasePunti').hidden = f !== 'punti'; $('faseStrati').hidden = f !== 'strati'; $('faseRiepilogo').hidden = f !== 'riepilogo'
  colonnaSinistra()
  disegno.conPunti = f === 'punti'; disegno.zone = f === 'colore' ? colore.corpi() : null; disegno.aggiorna(pannello.scheletro, null)
  stratiModello.attivo = f === 'strati'; pelle.attivo = f === 'strati'
  pannello.attivo = f === 'punti'; vista.scheletroVisibile = f === 'punti'; bambola.visibile = f === 'punti'; spezzato.visibile = f === 'punti'
  mostraPuntoInCorso()
  if (f === 'colore') { pannello.scegli(null); await colore.pronteRegole(); await conAttesa('Leggo i colori del modello…', () => colore.entra()) } else { colore.esci(); pannello.scegli(null) }
}
for (const b of document.querySelectorAll<HTMLButtonElement>('#fasi [data-fase]')) b.addEventListener('click', () => void apriFase(b.dataset.fase as Fase))

// ✂ PRENDI DALLA FETTA: lo strato cliccato nella fetta, seguito di fetta in fetta, va nella scelta azzurra del Colore
fette.suPrendi = async (piano, clic, tol, nome) => {
  const r = await conAttesa('Seguo lo strato di fetta in fetta…', () => {
    const s = colore.prepara(); if (!s) return null
    const t0 = performance.now(), p = prendiDallaFetta(s, piano, clic, tol); console.info(`Dalla fetta: ${Math.round(performance.now() - t0)} ms`); return p
  })
  if (!r) { avvisa('Nessuna linea del modello sotto il clic: clicca proprio sulla linea della fetta.'); return }
  const punto = pannello.nomeScelto
  await apriFase('colore')
  colore.aggiungiAScelta(r.facce, { azione: 'fetta', piano: nome, punto, triangoli: r.n, su_cm: r.su.cm, giu_cm: r.giu.cm })
  avvisa(`Dalla fetta: ${r.n.toLocaleString('it')} triangoli nella scelta azzurra (${r.su.cm.toLocaleString('it')} cm da un lato: ${r.su.fine}; ${r.giu.cm.toLocaleString('it')} cm dall'altro: ${r.giu.fine}). Ritocca e «✓ Registra».`, true)
}

/** Le zone del colore del modello (rilette dal fascicolo), poi la fase aperta. */
async function rileggiColore (c: StatoCatena[]) {
  const codice = aperto
  const c0 = (v: string) => codice && c.find((x) => x.voce === v)?.stato !== 'manca'
  const z = c0('colore') ? await chiama(() => window.banco.azione<{ dati: ZoneColore }>('banco.leggi', { codice, voce: 'colore' })) : null
  const p = c0('famiglie') ? await chiama(() => window.banco.azione<{ dati: PatternSalvati }>('banco.leggi', { codice, voce: 'famiglie' })) : null
  // le pieghe solo se valgono ancora (stesso calcolo): altrimenti si rifanno
  const g = codice && c.find((x) => x.voce === 'pieghe')?.stato === 'fatto' ? await chiama(() => window.banco.azione<{ dati: PiegheSalvate }>('banco.leggi', { codice, voce: 'pieghe' })) : null
  if (codice !== aperto) return
  pattern.carica(p?.dati ?? null); colore.carica(codice, z?.dati ?? null, g?.dati ?? null)
  // la scansione a pezzi (pezzi-proposta/1) diventa pezzi da rivedere, una volta sola per scansione
  const sp = c.find((x) => x.voce === 'pezzi_proposta')
  if (codice && sp && sp.stato !== 'manca') {
    const q = await chiama(() => window.banco.azione<{ dati: PezziProposta; contenuto: string }>('banco.leggi', { codice, voce: 'pezzi_proposta' }))
    const chiave = q ? 'scansione:' + q.contenuto.slice(0, 16) : ''
    if (q && codice === aperto && !colore.applicata(chiave)) {
      if (q.dati.facce !== vista.triangoli.length / 9) avvisa(`La scansione a pezzi è per un modello di ${q.dati.facce} triangoli: questo ne ha ${vista.triangoli.length / 9}. Non la uso.`)
      else {
        // DESTRA E SINISTRA (Nico 24/12): la zona «_sx» deve stare dal lato dei punti «_S» dello scheletro; una
        // scansione coi lati invertiti si corregge qui, una volta sola (una già giusta resta com'è)
        const st = (v: string) => c.find((x) => x.voce === v)?.stato ?? 'manca'
        const sk = st('scheletro') !== 'manca' ? await chiama(() => window.banco.azione<{ dati: Scheletro }>('banco.leggi', { codice, voce: 'scheletro' }))
          : st('scheletro_foto') !== 'manca' ? await chiama(() => window.banco.azione<{ dati: Scheletro }>('banco.leggi', { codice, voce: 'scheletro_foto' })) : null
        if (codice !== aperto) return
        const lati = decidiLati(q.dati, vista.triangoli, sk?.dati.punti ?? null)
        if (lati.esito === 'invertiti') { q.dati = scambiaLati(q.dati); avvisa(`La scansione aveva destra e sinistra scambiate (dal lato di chi guarda, ${lati.perche}): le ho girate sulla sinistra del modello.`) }
        else if (lati.esito === 'dubbio') avvisa('Destra e sinistra della scansione non sono chiare rispetto allo scheletro: controlla braccia e mani sx/dx.')
        // TAGLIO NEL SOLCO a catena (specifica 022): SPENTO di base dal 22/12 (interruttore), i pezzi della scansione
        // entrano come sono; acceso, si ritagliano lungo i solchi e i tagli incerti diventano «da guardare»
        const pz = taglioAutomaticoAcceso(localStorage.getItem(CHIAVE_TAGLIO_AUTOMATICO))
          ? await conAttesa('Taglio i pezzi lungo i solchi…', () => {
            try { const c = catenaNelSolco(salda(vista.triangoli), q.dati); return pezziDaProposta(c.proposta, 60, c.dubbi) } catch { return pezziDaProposta(q.dati) }
          })
          : pezziDaProposta(q.dati)
        colore.applica(chiave, pz)
        const dubbi = pz.filter((z) => z.nome.endsWith('da guardare')).length
        avvisa(`Scansione a pezzi: ${pz.length} pezzi da rivedere${dubbi ? `, ${dubbi} da guardare per primi` : ''}. Scegli una zona sul disegno.`, true)
      }
    }
  }
  if (fase === 'colore') { await colore.pronteRegole(); await conAttesa('Leggo i colori del modello…', () => colore.entra()) }
}

/**
 * Lo scheletro del modello: quello ritoccato se è ancora valido; se no si riparte dalle foto, tenendo i ritocchi di
 * prima, e lo si salva. Si rilegge dal fascicolo, non si ricalcola.
 */
async function rileggiScheletro (c: StatoCatena[], senzaRitocchi = false) {
  pannello.carica(null, null, false); $('infoScheletro').textContent = ''
  const st = (v: string) => c.find((x) => x.voce === v)?.stato ?? 'manca'
  if (!aperto || st('scheletro_foto') === 'manca') return
  const codice = aperto, f = await chiama(() => window.banco.azione<{ dati: ScheletroFoto }>('banco.leggi', { codice, voce: 'scheletro_foto' }))
  if (!f || codice !== aperto) return
  descriviScheletro(f.dati, st('scheletro_foto') === 'da rifare' ? ' · le foto sono da rifare (calcolo aggiornato)' : '')
  const vecchio = st('scheletro') === 'manca' ? null : await chiama(() => window.banco.azione<{ dati: Scheletro }>('banco.leggi', { codice, voce: 'scheletro' }))
  if (codice !== aperto) return
  if (vecchio && st('scheletro') === 'fatto' && !senzaRitocchi) { pannello.carica(codice, vecchio.dati, st('spezzato') !== 'cancello'); return }
  pannello.carica(codice, daFoto(f.dati, senzaRitocchi ? null : vecchio?.dati), false)
  await pannello.salva()
}

function descriviScheletro (sk: ScheletroFoto, nota = '') {
  const pt = Object.entries(sk.punti), segnati = pt.filter(([, p]) => p.segnato).length
  // lo scheletro rimesso da una copia (es. Vulkaros 22/12) non sa da che angolo è stato fotografato: niente «undefined°»
  const davanti = typeof sk.base === 'number' ? `, davanti a ${sk.base}°` : ''
  if (segnati) { $('infoScheletro').textContent = `${segnati} punti segnati a mano, ${pt.length - segnati} stimati dalla bambola${davanti}.${nota}`; return }
  const peggio = pt.reduce((a, b) => (b[1].scarto_cm > a[1].scarto_cm ? b : a), pt[0])
  $('infoScheletro').textContent = `${pt.length} punti${davanti}. Scarto più grande: ${peggio[0].replace('_D', ' dx').replace('_S', ' sx')} ${peggio[1].scarto_cm.toLocaleString('it')} cm.${nota}`
}

async function scheletroFoto (base?: number) {
  if (!aperto) return
  segna.chiudi()
  // se nelle foto non c'è una figura umana (BD-0017), si passa ai clic di Nico
  let noFigura = false
  $('attesa').textContent = 'Foto del modello da 9 angoli e pose in ogni foto… (la prima volta carico il riconoscitore)'
  const codice = aperto, r = await chiamaComune(() => window.banco.scheletroFoto(codice, base), { attesa: $('attesa'), avvisa: (t) => avvisa(t), suErrore: (c) => { noFigura = c === 'BD-0017' } })
  if (!r) { if (noFigura && codice === aperto && fase === 'punti') segna.apri('Il riconoscitore non trova la figura: segnala tu con pochi clic.'); return }
  if (codice === aperto) { disegnaCatena(r.catena); await rileggiScheletro(r.catena) }
  void disegnaElenco()
}

$('bScheletro').addEventListener('click', () => void scheletroFoto())
$('bPartiQui').addEventListener('click', () => void scheletroFoto(vista.angolo()))

// ✋ SEGNA A MANO: i clic di Nico diventano lo scheletro del modello (voce «scheletro_foto», metodo «segnato»); i ritocchi
// di prima non coprono i punti nuovi. Mentre si segna lo scheletro e i suoi tasti tacciono.
const segna = new SegnaAMano(vista, $)
segna.riposo = () => bambola.riferimento()
segna.suStato = (a) => { pannello.attivo = !a && fase === 'punti'; vista.scheletroVisibile = !a && fase === 'punti'; if (a) pannello.scegli(null); mostraPuntoInCorso() }
segna.suFine = async (punti, base, rif) => {
  if (!aperto) return
  const codice = aperto, nome = $('titolo').textContent?.split(' · ')[0] ?? ''
  const r = await chiama(() => window.banco.azione<{ voce: VoceSalvata; catena: StatoCatena[] }>('banco.scheletro-segnato', { codice, nome, base, bambola: rif, punti }), 'Salvo lo scheletro…')
  if (!r || codice !== aperto) return
  disegnaCatena(r.catena); await rileggiScheletro(r.catena, true); void disegnaElenco()
  const n = Object.values(punti).filter((p) => p.segnato).length
  avvisa(`Scheletro dai tuoi clic: ${n} punti segnati, ${Object.keys(punti).length - n} stimati${rif ? ' dalla bambola' : ''}. È una bozza: controllalo e poi «✓ Scheletro ufficiale».`, true)
}
$('bSegna').addEventListener('click', () => { if (aperto && fase === 'punti') segna.apri() })

// 🖐 MANI: i punti della mano (palmo, nocche, giunti, punte) dove li porta la mano della bambola; poi si sistemano con
// gli stessi attrezzi dello scheletro, guardando da vicino
// Nel disegno: la schermata della mano li stima da sola la prima volta che si apre (niente tutto schermo).
function stimaMano (l: '_S' | '_D'): boolean {
  const P = pannello.punti, nome = l === '_S' ? 'sx' : 'dx'
  if (!P) { avvisa('Prima serve lo scheletro: «🎥 Scheletro dalle foto» o «✋ Segna a mano».'); return false }
  if (P['palmo' + l]) return true
  const st = bambola.mano(l, P)
  if (!st) { avvisa(bambola.riferimento() ? `Per la mano ${nome} servono polso e gomito nello scheletro.` : 'Per la mano serve una bambola: sceglila qui a destra o «📥 Porta una bambola…».'); return false }
  const n = pannello.aggiungi(st, 'dalla mano della bambola')
  avvisa(`Mano ${nome}: ${n} punti stimati dalla mano della bambola. Sistemali: scegli sul disegno, clicca sul modello, poi «⊙ Al centro» o C.`, true)
  return true
}
for (const [id, s] of [['bManoS', 'manoS'], ['bManoD', 'manoD']] as const) $(id).addEventListener('click', () => disegno.apri(s))
$('bApri').addEventListener('click', () => void mostra(() => window.banco.scegliModello()))
$('bRestituisci').addEventListener('click', async () => {
  if (!aperto) return
  const codice = aperto, r = await chiama(() => window.banco.azione<{ percorso: string }>('banco.restituisci', { codice }))
  if (!r) return
  avvisa(`Il file è tornato in ${r.percorso}. Le analisi restano nel Banco.`, true)
  ;($('bRestituisci') as HTMLButtonElement).disabled = true
  void disegnaElenco()
})
$('bImporta').addEventListener('click', async () => {
  if (!aperto) return
  const codice = aperto, r = await chiama(() => window.banco.scegliAnalisi(codice))
  if (!r) return
  avvisa(r.importate.length ? `Importate: ${r.importate.join(', ')}` + (r.saltate.length ? ` · già fatte, lasciate: ${r.saltate.join(', ')}` : '') : 'Niente di nuovo da importare', true)
  const c = await chiama(() => window.banco.azione<StatoCatena[]>('banco.catena', { codice }))
  if (c) disegnaCatena(c)
  if (c && codice === aperto && r.importate.some((v) => v === 'zone' || v === 'pezzi')) void riconoscitore.apri(codice, c)
  void disegnaElenco()
})
void disegnaElenco()
apriFase(fase)

// la scheda può arrivare col modello da aprire (riaperta all'avvio, o aperta dalla libreria di un'altra scheda)
const daAprire = new URLSearchParams(location.search).get('modello')
if (daAprire) void mostra(() => window.banco.riapri(daAprire))
// lavoro non salvato: chiudendo la scheda (✕, Ctrl+W) o il Banco si chiede prima
// prima di chiudere la scheda o il programma: il conto di ciò che non è sul disco (base comune, Nico 22/12)
registraLavoroNonSalvato({
  conto: () => {
    const v = new Set(falliti)
    if (pannello.daSalvare) v.add('punti dello scheletro')
    if (colore.daSalvare) v.add('zone e pezzi')
    return [...v]
  },
  salvaTutto: async () => { if (colore.daSalvare || falliti.has('zone e pezzi')) await colore.salva(); if (pannello.daSalvare || falliti.has('punti dello scheletro')) await pannello.salva() },
})
