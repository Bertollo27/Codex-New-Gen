// LA PAGINA del Banco di scultura: sceglie la scultura, tiene l'elenco delle versioni, la barra e gli strumenti, e
// collega i pezzi (vista, gesti, masse, chat, misure). Nessun salvataggio qui: le versioni e la chat le salva il
// programma (window.scultura); la superficie la fa il motore in sottofondo.
import type { Messaggio, Scultura, Versione } from '../forme/ricetta.ts'
import { differenze } from '../motore/ricette.ts'
import { S, $, avvisa, esc } from './stato.ts'
import { azione, chiama } from './chiamate.ts'
import { I, imp, pannello, suImpostazioni } from './strumenti.ts'
import { aggiornaFantasma, aggiornaTitolo, applica, apriVersione, dopoRete, ricalcola, suModifica, traduci } from './lavoro.ts'
import { disegnaManiglie, elencoMasse, schedaMassa, suParla } from './masse.ts'
import { collegaChat, disegnaChat, disegnaSegni, parlaDi } from './chat.ts'
import { disegnaStira, pulisciZone } from './gesti.ts'
import { PANNELLO_RIGHELLO, PANNELLO_SEZIONE, aggiornaSezione, caricaRiferimento, disegnaMisure, elencaMisure, guardaDa, piazzaRif, righello } from './misure.ts'
import { colora } from './vista.ts'
import { sfogliaLibreria } from './libreria.ts'
import './solidi.ts'
import { annullaPasso, riprendi, scarta } from './bozza.ts'
import { annullaModello, ultimoFuModello } from './maglia.ts'
import { aggiorna as aggiornaTavolo, avviaTavolo, collegaSculture, dopoScultura, inquadraTutto, ricordaScultura, sculturaDelTavolo } from './tavolo.ts'

// ---------- strumenti e pannelli
function usa (t: string) {
  S.attrezzo = t
  document.querySelectorAll<HTMLButtonElement>('#attrezzi button').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.t === t)))
  pannello(t === 'sezione' ? PANNELLO_SEZIONE : t === 'righello' ? PANNELLO_RIGHELLO : '')
  $('#scheda').hidden = t !== 'scegli'
  if (t !== 'zona' && t !== 'stira') pulisciZone()
  if (t !== 'righello') righello.a = null
  disegnaManiglie(); aggiornaSezione(); disegnaMisure(); elencaMisure()
}
$('#attrezzi').addEventListener('click', (e) => { const b = (e.target as HTMLElement).closest<HTMLButtonElement>('button'); if (b?.dataset.t) usa(b.dataset.t) })
$('#bPunto').addEventListener('click', () => usa('punto')); $('#bFreccia').addEventListener('click', () => usa('freccia'))
suImpostazioni((t) => {
  if (t === 'scegli') { disegnaManiglie(); colora(!!imp.scegli.colori) }
  if (t === 'riferimento') piazzaRif()
  if (t === 'sezione') aggiornaSezione()
  if (t === 'righello') disegnaMisure()
  if (t === 'stira') disegnaStira()
}, (id) => {
  if (id === 'ridisegna') usa(S.attrezzo)
  else if (id === 'zonaNuova' || id === 'stiraNuova') pulisciZone()
  else if (id === 'mSvuota' || id === 'mInverti') applica([{ t: 'maschera-tutta', p: [0, 0, 0], r: 0.01, f: 1, modo: id === 'mSvuota' ? 'svuota' : 'inverti' }])
  else if (id === 'rCarica') caricaRiferimento()
  else if (id === 'rGuarda') guardaDa(String(I('riferimento').vista))
  else if (id === 'mCancella') { righello.misure = []; righello.a = null; disegnaMisure(); elencaMisure() }
})
dopoRete(() => { disegnaManiglie(); aggiornaSezione(); dopoScultura() })
suModifica(() => elencoVersioni())
suParla(parlaDi)

// ---------- sculture e versioni
const DA: Record<string, string> = { scultore: 'scultore', regole: 'regole dello scultore', claude: 'Claude', nico: 'Nico', tradotta: 'ritocchi tradotti' }
const ora = (s: string) => { const d = new Date(s); return Number.isNaN(d.getTime()) ? '' : d.toLocaleString('it-IT', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' }) }
function elencoVersioni () {
  $('#versioni').innerHTML = S.versioni.map((v, i) => `<li data-i="${i}" class="${i === S.att ? 'attiva' : ''}${v.annullata ? ' annullata' : ''}"><b>v${v.n}</b> · ${esc(DA[v.da] ?? v.da)}${v.annullata ? ' · annullata' : ''}<small>${esc(v.nota)}</small><small>${esc(ora(v.quando))}${v.tratti.length ? ` · ${v.tratti.length} ritocchi` : ''}</small></li>`).join('')
    + (S.modificata ? '<li class="attiva"><b>In lavorazione</b><small>Modifiche non ancora salvate</small></li>' : '')
  aggiornaTitolo()
}
let confermaT = 0
function lasciaModifiche () { if (!S.modificata || Date.now() - confermaT < 4000) return true; confermaT = Date.now(); avvisa('Hai modifiche non salvate: clicca di nuovo per lasciarle, oppure «Salva versione».', true); return false }
$('#versioni').addEventListener('click', (e) => {
  const li = (e.target as HTMLElement).closest<HTMLElement>('li[data-i]'); if (!li || !lasciaModifiche()) return
  if (S.modificata) void scarta()
  apriVersione(Number(li.dataset.i)); dopoApertura()
})
function dopoApertura () { if (S.scelta && !S.ric.masse.some((m) => m.id === S.scelta) && !S.ric.base.some((m) => m.id === S.scelta)) S.scelta = null; elencoMasse(); elencoVersioni(); schedaMassa() }

/** Apre (o riapre) la scultura: n = versione da aprire; −1 = l'ultima non annullata; senza n resta dov'era. */
async function apri (codice: string, n?: number) {
  const r = await azione<{ scultura: Scultura; versioni: Versione[]; chat: Messaggio[] }>('scultura.apri', { codice }); if (!r) return
  const cambia = codice !== S.codice; S.codice = codice; S.versioni = r.versioni; S.chat = r.chat
  if (cambia) await ricordaScultura(codice)
  let i = n == null || n < 0 ? -1 : r.versioni.findIndex((v) => v.n === n)
  if (i < 0) i = n == null && !cambia && !S.modificata ? Math.min(S.att, r.versioni.length - 1) : r.versioni.map((v) => !v.annullata).lastIndexOf(true)
  if (cambia || n != null || !S.modificata) {
    apriVersione(i)
    // lavoro non salvato di una volta precedente (chiusura improvvisa, o scultura lasciata con modifiche): riprende da lì
    if (n == null || n < 0) { const b = await riprendi(); if (b) { void ricalcola(); avvisa(`Ripreso il lavoro non salvato del ${ora(b.quando)}: «Salva versione» per tenerlo, Annulla per tornare indietro`) } }
    dopoApertura()
  } else elencoVersioni()
  disegnaChat(); disegnaSegni(); elencoSculture()
}
function elencoSculture () {
  $('#sculture').innerHTML = S.sculture.map((s) => `<option value="${esc(s.codice)}" ${s.codice === S.codice ? 'selected' : ''}>${esc(s.codice)} · ${esc(s.nome)}</option>`).join('')
}
$('#sculture').addEventListener('change', (e) => { if (!lasciaModifiche()) { elencoSculture(); return } void apri((e.target as HTMLSelectElement).value, -1) })
async function nuova (f: () => Promise<Scultura | null>) {
  if (!lasciaModifiche()) return
  const s = await f(); if (!s) return
  S.sculture = (await azione<Scultura[]>('scultura.elenco')) ?? S.sculture; S.modificata = false; await apri(s.codice, -1)
}
$('#bEsempio').addEventListener('click', () => void nuova(() => chiama(() => window.scultura.esempio())))
$('#bRicetta').addEventListener('click', () => void nuova(() => chiama(() => window.scultura.scegliRicetta())))

// ---------- barra
async function salvaVersione (da: Versione['da'], nota: string) {
  const v = await azione<Versione>('scultura.salvaVersione', { codice: S.codice, da, nota, ricetta: S.ric, tratti: S.tratti }); if (!v) return null
  S.modificata = false; await apri(S.codice, v.n); return v
}
function descriviModifiche () {
  const v = S.versioni[S.att], parti: string[] = [], diff = differenze(v.ricetta, S.ric), nt = S.tratti.length - v.tratti.length
  if (diff.length) parti.push(diff.length > 3 ? `${diff.length} misure cambiate` : diff.join('; '))
  if (nt > 0) parti.push(nt + (nt > 1 ? ' ritocchi' : ' ritocco'))
  return 'Modifiche di Nico: ' + (parti.join(' · ') || 'nessuna')
}
$('#salva').addEventListener('click', async () => { if (!S.modificata) { avvisa('Non hai modifiche da salvare'); return } const v = await salvaVersione('nico', descriviModifiche()); if (v) avvisa(`Salvata v${v.n}`) })
collegaChat((n) => apri(S.codice, n), async () => !S.modificata || !!(await salvaVersione('nico', descriviModifiche())))
$('#confronta').addEventListener('change', () => void aggiornaFantasma())

function annulla () {
  if (ultimoFuModello() && annullaModello()) { avvisa('Annullato l\'ultimo gesto sul modello'); return }
  const v = S.versioni[S.att]
  if (annullaPasso()) { void ricalcola(); dopoApertura(); avvisa(S.modificata ? 'Annullata l\'ultima modifica' : `Tornato alla versione v${v.n}`); return }
  if (S.tratti.length > v.tratti.length) { S.tratti.pop(); void ricalcola(); avvisa('Tolto l\'ultimo ritocco') } else if (S.modificata) { void scarta(); apriVersione(S.att); dopoApertura(); avvisa(`Tornato alla versione v${v.n}`) } else avvisa('Niente da annullare in questa versione: scegli una versione precedente nell\'elenco.')
}
$('#annulla').addEventListener('click', annulla)

$('#traduci').addEventListener('click', async () => {
  if (!S.tratti.length) { avvisa('Non ci sono ritocchi da trasformare'); return }
  const r = await traduci()
  if (!r?.ricetta || !r.cambiate) { avvisa('I ritocchi sono troppo piccoli o fini per diventare misure dei muscoli: restano come ritocchi.'); return }
  const prima = S.versioni[S.att].n, diff = differenze(S.ric, r.ricetta)
  S.ric = r.ricetta; S.tratti = []
  const v = await salvaVersione('tradotta', `${r.cambiate} masse cambiate dai ritocchi`)
  if (v) await azione('scultura.nota', { codice: S.codice, chi: 'regole', testo: `Ho trasformato i tuoi ritocchi in misure (v${v.n}). I dettagli fini come solchi e spigoli si perdono: se servono, torna alla v${prima}.`, lista: diff, versione: v.n })
  await apri(S.codice, v?.n)
})

// ---------- tasti: Ctrl+Z annulla, [ e ] cambiano la misura del pennello, F inquadra il tavolo, Ctrl+N finestra nuova
addEventListener('keydown', (e) => {
  if ((e.target as HTMLElement).closest('textarea,input,select')) return
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'z') { e.preventDefault(); annulla(); return }
  if ((e.key === '[' || e.key === ']') && 'raggio' in I()) { const v = I(); v.raggio = Math.max(0.5, Math.min(10, v.raggio + (e.key === ']' ? 0.5 : -0.5))); usa(S.attrezzo); return }
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'n') { e.preventDefault(); void chiama(() => window.scultura.nuovaFinestra()); return }
  if (e.key.toLowerCase() === 'f' && !e.ctrlKey) inquadraTutto()
})

// ---------- la porta di Claude: quando Claude cambia qualcosa da fuori, la finestra si rilegge; per le foto si gira
window.scultura.suEvento(async (x) => {
  if (x.tipo === 'aggiorna') {
    await aggiornaTavolo()
    S.sculture = (await azione<Scultura[]>('scultura.elenco')) ?? S.sculture
    const sua = sculturaDelTavolo()
    if (sua && sua !== S.codice && !S.modificata) await apri(sua, -1); else if (S.codice) await apri(S.codice)
  } else if (x.tipo === 'vista' && x.vista !== 'com-è') inquadraTutto(x.vista)
})

collegaSculture((c) => apri(c, -1), () => S.modificata)

// ---------- avvio: il tavolo di questa finestra, la sua scultura (o l'ultima, o una nuova dall'esempio)
void (async () => {
  usa('scegli')
  S.sculture = (await azione<Scultura[]>('scultura.elenco')) ?? []
  if (!S.sculture.length) { const s = await chiama(() => window.scultura.esempio()); if (s) S.sculture = [s] }
  await sfogliaLibreria(); await avviaTavolo()
  const sua = sculturaDelTavolo()
  const c = sua && S.sculture.some((s) => s.codice === sua) ? sua : S.sculture[S.sculture.length - 1]?.codice
  if (c) await apri(c, -1)
  inquadraTutto()
})()
