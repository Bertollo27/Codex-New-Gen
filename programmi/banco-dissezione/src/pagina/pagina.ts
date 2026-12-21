// LA PAGINA del Banco: disegna e chiama il programma per nome (window.banco). Nessuna logica del Banco, nessun
// salvataggio qui: lo stato vero sta nel fascicolo, la pagina lo rilegge dopo ogni azione.
import type { RigaElenco, StatoCatena } from '../forme/fascicolo.ts'
<<<<<<< HEAD
import type { Scheletro, ScheletroFoto } from '../scheletro/forme.ts'
import { daFoto } from '../scheletro/partenza.ts'
import { Fette } from './fette.ts'
import { PannelloScheletro } from './scheletro.ts'
=======
import type { ScheletroFoto } from '../scheletro/forme.ts'
>>>>>>> origin/main
import type { ModelloAperto, PortaBanco, Risposta } from '../forme/pagina.ts'
import { chiama as chiamaComune } from '../../../comune/src/pagina/chiama.ts'
import { Vista3d } from './vista3d.ts'

declare global { interface Window { banco: PortaBanco } }
const $ = <T extends HTMLElement = HTMLElement>(id: string) => document.getElementById(id) as T
const SEGNO: Record<StatoCatena['stato'], string> = { fatto: '✓', 'da rifare': '↻', cancello: '🔒', manca: '·' }
const vista = new Vista3d($('vista'))
const fette = new Fette($('fette'), () => vista.triangoli)
let aperto: string | null = null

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
    li.textContent = r.nome; s.textContent = ` ${r.fatte} fatte · ${r.aperto.replace('T', ' ')}`; li.append(document.createElement('br'), s)
    li.classList.toggle('scelto', r.codice === aperto); li.title = r.codice
    li.addEventListener('click', () => void mostra(() => window.banco.riapri(r.codice)))
    return li
  }))
}

async function mostra (f: () => Promise<Risposta<ModelloAperto | null>>) {
  const m = await chiama(f, 'Apro il modello…')
  if (!m) return
  aperto = m.fascicolo.codice
  try {
    const { triangoli, altezza } = await vista.mostra(m.nome, m.contenuto)
    $('titolo').textContent = `${m.nome} · ${m.fascicolo.codice} · ${Math.round(triangoli).toLocaleString('it')} triangoli · ${altezza.toFixed(2)} m${m.nuovo ? ' · nuovo' : ''}`
  } catch (e) { avvisa(`Il modello non si riesce a mostrare: ${(e as Error).message}`) }
  ;($('bImporta') as HTMLButtonElement).disabled = false
  ;($('bScheletro') as HTMLButtonElement).disabled = false; ($('bPartiQui') as HTMLButtonElement).disabled = false
  void rileggiScheletro(m.catena)
  ;($('bRestituisci') as HTMLButtonElement).disabled = !m.fascicolo.modello
  const cosa = [m.giaDentro ? 'Era già nella libreria: il file che hai scelto è rimasto dov\'era' : '', m.importate.length ? `Analisi del cantiere entrate: ${m.importate.join(', ')}` : '']
  if (cosa.some(Boolean)) avvisa(cosa.filter(Boolean).join(' · '), true)
  disegnaCatena(m.catena); void disegnaElenco()
}

<<<<<<< HEAD
const pannello = new PannelloScheletro(vista, fette, chiama, $)
pannello.suCatena = (c) => { disegnaCatena(c); void disegnaElenco() }

/**
 * Lo scheletro del modello: quello ritoccato se è ancora valido; se no si riparte dalle foto, tenendo i ritocchi di
 * prima, e lo si salva. Si rilegge dal fascicolo, non si ricalcola.
 */
async function rileggiScheletro (c: StatoCatena[]) {
  pannello.carica(null, null, false); $('infoScheletro').textContent = ''
  const st = (v: string) => c.find((x) => x.voce === v)?.stato ?? 'manca'
  if (!aperto || st('scheletro_foto') === 'manca') return
  const codice = aperto, f = await chiama(() => window.banco.azione<{ dati: ScheletroFoto }>('banco.leggi', { codice, voce: 'scheletro_foto' }))
  if (!f || codice !== aperto) return
  descriviScheletro(f.dati, st('scheletro_foto') === 'da rifare' ? ' · le foto sono da rifare (calcolo aggiornato)' : '')
  const vecchio = st('scheletro') === 'manca' ? null : await chiama(() => window.banco.azione<{ dati: Scheletro }>('banco.leggi', { codice, voce: 'scheletro' }))
  if (codice !== aperto) return
  if (vecchio && st('scheletro') === 'fatto') { pannello.carica(codice, vecchio.dati, st('spezzato') !== 'cancello'); return }
  pannello.carica(codice, daFoto(f.dati, vecchio?.dati), false)
  await pannello.salva()
}

function descriviScheletro (sk: ScheletroFoto, nota = '') {
=======
/** Lo scheletro già salvato nel fascicolo, se c'è ed è valido: si rilegge, non si ricalcola. */
async function rileggiScheletro (c: StatoCatena[]) {
  vista.mostraScheletro(null); $('infoScheletro').textContent = ''
  const s = c.find((x) => x.voce === 'scheletro_foto')
  if (!aperto || !s || s.stato === 'manca' || s.stato === 'cancello') return
  const codice = aperto, a = await chiama(() => window.banco.azione<{ dati: ScheletroFoto }>('banco.leggi', { codice, voce: 'scheletro_foto' }))
  if (a && codice === aperto) descriviScheletro(a.dati, s.stato === 'da rifare' ? ' · da rifare: ' + s.nota : '')
}

function descriviScheletro (sk: ScheletroFoto, nota = '') {
  vista.mostraScheletro(sk.punti)
>>>>>>> origin/main
  const pt = Object.entries(sk.punti), peggio = pt.reduce((a, b) => (b[1].scarto_cm > a[1].scarto_cm ? b : a), pt[0])
  $('infoScheletro').textContent = `${pt.length} punti, davanti a ${sk.base}°. Scarto più grande: ${peggio[0].replace('_D', ' dx').replace('_S', ' sx')} ${peggio[1].scarto_cm.toLocaleString('it')} cm.${nota}`
}

async function scheletroFoto (base?: number) {
  if (!aperto) return
  const codice = aperto, r = await chiama(() => window.banco.scheletroFoto(codice, base), 'Foto del modello da 9 angoli e pose in ogni foto… (la prima volta carico il riconoscitore)')
  if (!r) return
<<<<<<< HEAD
  if (codice === aperto) { disegnaCatena(r.catena); await rileggiScheletro(r.catena) }
=======
  if (codice === aperto) { descriviScheletro(r.scheletro); disegnaCatena(r.catena) }
>>>>>>> origin/main
  void disegnaElenco()
}

$('bScheletro').addEventListener('click', () => void scheletroFoto())
$('bPartiQui').addEventListener('click', () => void scheletroFoto(vista.angolo()))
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
  void disegnaElenco()
})
void disegnaElenco()
