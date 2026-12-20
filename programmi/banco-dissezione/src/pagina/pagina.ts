// LA PAGINA del Banco: disegna e chiama il programma per nome (window.banco). Nessuna logica del Banco, nessun
// salvataggio qui: lo stato vero sta nel fascicolo, la pagina lo rilegge dopo ogni azione.
import type { RigaElenco, StatoCatena } from '../forme/fascicolo.ts'
import type { ModelloAperto, PortaBanco, Risposta } from '../forme/pagina.ts'
import { Vista3d } from './vista3d.ts'

declare global { interface Window { banco: PortaBanco } }
const $ = <T extends HTMLElement = HTMLElement>(id: string) => document.getElementById(id) as T
const SEGNO: Record<StatoCatena['stato'], string> = { fatto: '✓', 'da rifare': '↻', cancello: '🔒', manca: '·' }
const vista = new Vista3d($('vista'))
let aperto: string | null = null

function avvisa (testo: string, info = false) {
  const a = $('avviso'); a.textContent = testo; a.hidden = false; a.classList.toggle('info', info)
  clearTimeout(Number(a.dataset.t)); a.dataset.t = String(setTimeout(() => { a.hidden = true }, 6000))
}

/** Ogni chiamata passa da qui: se va male, Nico vede il messaggio col codice. Il segno d'attesa compare dopo 0,6 s. */
async function chiama<T> (f: () => Promise<Risposta<T>>): Promise<T | null> {
  const t = setTimeout(() => { $('attesa').hidden = false }, 600)
  try {
    const r = await f()
    if (!r.ok) { avvisa(`${r.messaggio} (${r.codice})`); return null }
    return r.valore
  } finally { clearTimeout(t); $('attesa').hidden = true }
}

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
  const m = await chiama(f)
  if (!m) return
  aperto = m.fascicolo.codice
  try {
    const { triangoli, altezza } = await vista.mostra(m.nome, m.contenuto)
    $('titolo').textContent = `${m.nome} · ${m.fascicolo.codice} · ${Math.round(triangoli).toLocaleString('it')} triangoli · ${altezza.toFixed(2)} m${m.nuovo ? ' · nuovo' : ''}`
  } catch (e) { avvisa(`Il modello non si riesce a mostrare: ${(e as Error).message}`) }
  ;($('bImporta') as HTMLButtonElement).disabled = false
  ;($('bRestituisci') as HTMLButtonElement).disabled = !m.fascicolo.modello
  const cosa = [m.giaDentro ? 'Era già nella libreria: il file che hai scelto è rimasto dov\'era' : '', m.importate.length ? `Analisi del cantiere entrate: ${m.importate.join(', ')}` : '']
  if (cosa.some(Boolean)) avvisa(cosa.filter(Boolean).join(' · '), true)
  disegnaCatena(m.catena); void disegnaElenco()
}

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
