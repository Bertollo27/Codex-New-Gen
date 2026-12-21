// LA PAGINA della Bottega: disegna e chiama il programma per nome (window.bottega). Nessuna logica della Bottega e
// nessun salvataggio qui: i valori li calcola il programma (bottega.risolvi), la pagina tiene solo la scelta in corso.
import type { InArrivo, Risolto, Scelta, StileInBottega, Valori } from '../forme/stile.ts'
import { chiama as chiamaComune } from '../../../comune/src/pagina/chiama.ts'
import { registraLavoroNonSalvato } from '../../../comune/src/pagina/chiusura.ts'
import { CHIAVE_STILE, type PortaBottega, type Risposta } from '../forme/pagina.ts'

declare global { interface Window { bottega: PortaBottega } }
const $ = <T extends HTMLElement = HTMLElement>(id: string) => document.getElementById(id) as T
const el = <K extends keyof HTMLElementTagNameMap>(tag: K, testo = '', classe = ''): HTMLElementTagNameMap[K] => {
  const e = document.createElement(tag); if (testo) e.textContent = testo; if (classe) e.className = classe; return e
}
const PREDEFINITI = new Set(['Valori di base', 'Spento'])
let stili: StileInBottega[] = [], scelto: string | null = null, scelta: Scelta = {}
// la scheda (Nico 21/12, schede come un browser): «bottega» = il catalogo; un codice STL = quello stile da solo
const SCHEDA = new URLSearchParams(location.search).get('scheda') ?? 'bottega'
const SOLO = CHIAVE_STILE.test(SCHEDA) ? SCHEDA : null
if (SOLO) { scelto = SOLO; document.body.classList.add('sola') }
const immagini = new Map<string, string>()

function avvisa (testo: string, info = false) {
  const a = $('avviso'); a.textContent = testo; a.hidden = false; a.classList.toggle('info', info)
  clearTimeout(Number(a.dataset.t)); a.dataset.t = String(setTimeout(() => { a.hidden = true }, 6000))
}

/** Ogni chiamata passa da qui (base comune): se va male, Nico vede il messaggio col codice; l'attesa dopo 0,6 s. */
const chiama = <T>(f: () => Promise<Risposta<T>>) => chiamaComune(f, { attesa: $('attesa'), avvisa: (t) => avvisa(t) })
/** Le azioni che scrivono sul disco: se una non riesce l'avviso «⚠ Non salvato» resta fisso finché la prossima riesce. */
const SCRIVONO = new Set(['bottega.aggiungi', 'bottega.togli', 'bottega.rimetti', 'bottega.versione', 'bottega.salvaProfilo', 'bottega.cancellaProfilo', 'bottega.annulla', 'bottega.ripeti'])
const COSA: Record<string, string> = { 'bottega.aggiungi': 'lo stile aggiunto', 'bottega.togli': 'lo stile tolto', 'bottega.rimetti': 'lo stile rimesso', 'bottega.versione': 'il cambio di versione', 'bottega.salvaProfilo': 'il profilo', 'bottega.cancellaProfilo': 'il profilo cancellato', 'bottega.annulla': "l'annulla", 'bottega.ripeti': 'il ripeti' }
let fallito: string | null = null
function esito (ok: boolean, cosa: string) {
  const n = $('nonSalvato'); fallito = ok ? null : cosa
  if (ok) n.hidden = true
  else { n.textContent = `⚠ Non salvato: ${cosa}`; n.hidden = false }
}
async function azione<T> (nome: string, dati?: unknown): Promise<T | null> {
  const r = await chiama(() => window.bottega.azione<T>(nome, dati))
  if (SCRIVONO.has(nome)) { esito(r !== null, COSA[nome] ?? nome); void contaAnnulla() }
  return r
}

/** «↶ Annulla» e «↷ Ripeti» dicono quante modifiche si possono annullare e ripetere (lo storico sta sul disco). */
async function contaAnnulla () {
  const [n, r] = await Promise.all([chiama(() => window.bottega.azione<number>('bottega.annullabili')), chiama(() => window.bottega.azione<number>('bottega.ripetibili'))])
  const b = $<HTMLButtonElement>('bAnnulla'); b.disabled = !n; b.textContent = n ? `↶ Annulla (${n})` : '↶ Annulla'
  const c = $<HTMLButtonElement>('bRipeti'); c.disabled = !r; c.textContent = r ? `↷ Ripeti (${r})` : '↷ Ripeti'
}
async function ripetiUltima () {
  if ($<HTMLButtonElement>('bRipeti').disabled) return
  const r = await azione<{ chiave: string }>('bottega.ripeti')
  if (r) { avvisa(r.chiave === 'catalogo' ? 'Ripetuto: il catalogo è tornato come prima dell\'annulla' : `Ripetuto: i profili di ${r.chiave.slice(8)} sono tornati come prima dell'annulla`, true); scelta = {}; await ricarica() }
}
async function annullaUltima () {
  if ($<HTMLButtonElement>('bAnnulla').disabled) return
  const r = await azione<{ chiave: string }>('bottega.annulla')
  if (r) { avvisa(r.chiave === 'catalogo' ? 'Annullato: il catalogo è tornato com\'era' : `Annullato: i profili di ${r.chiave.slice(8)} sono tornati com'erano`, true); scelta = {}; await ricarica() }
}

async function ricarica () {
  const [a, b] = await Promise.all([azione<StileInBottega[]>('bottega.elenco'), azione<InArrivo[]>('bottega.inArrivo')])
  if (a) stili = a
  disegnaElenco(); if (b) disegnaArrivo(b)
  await disegnaScheda()
}

function disegnaElenco () {
  $('stili').replaceChildren(...(stili.length ? stili.map((x) => {
    const li = el('li'), stato = el('span', x.riga.stato === 'in_uso' ? 'in uso' : 'tolto', `stato ${x.riga.stato}`)
    li.append(el('span', x.stile.nome), stato, el('small', `${x.riga.codice} · v${x.riga.versione}`))
    li.classList.toggle('tolto', x.riga.stato === 'tolto'); li.classList.toggle('scelto', x.riga.codice === scelto)
    li.tabIndex = 0
    const apri = () => { scelto = x.riga.codice; scelta = {}; disegnaElenco(); void disegnaScheda() }
    li.addEventListener('click', apri); li.addEventListener('keydown', (e) => { if (e.key === 'Enter') apri() })
    return li
  }) : [el('li', 'Nessuno stile: aggiungine uno validato.', 'tenue')]))
}

function disegnaArrivo (aa: InArrivo[]) {
  $('arrivo').replaceChildren(...(aa.length ? aa.map((a) => {
    const li = el('li'), nome = a.nome ? `${a.codice} · ${a.nome} v${a.versione}` : a.cartella.split(/[\\/]/).pop() ?? ''
    li.append(el('span', nome), el('span', a.stato, `stato ${a.stato.replace(' ', '-')}`))
    if (a.motivo) li.append(el('small', a.motivo))
    if (a.stato === 'nuovo' || a.stato === 'versione nuova') {
      const b = el('button', 'Aggiungi'); b.type = 'button'
      b.addEventListener('click', async () => {
        const r = await azione<{ giaDentro: boolean }>('bottega.aggiungi', { cartella: a.cartella })
        if (r) { avvisa(`${a.codice} è in bottega`, true); scelto = a.codice ?? scelto; scelta = {}; await ricarica() }
      })
      li.append(b)
    }
    return li
  }) : [el('li', 'Niente in arrivo.', 'tenue')]))
}

async function immagine (codice: string, versione: number, n: number): Promise<string | null> {
  const k = `${codice}/v${versione}/${n}`
  if (!immagini.has(k)) {
    const b = await chiama(() => window.bottega.esempio(codice, n))
    if (!b) return null
    immagini.set(k, URL.createObjectURL(new Blob([new Uint8Array(b)])))
  }
  return immagini.get(k)!
}

function bottone (testo: string, f: () => void, disabilitato = false, titolo = '') {
  const b = el('button', testo); b.type = 'button'; b.disabled = disabilitato; if (titolo) b.title = titolo
  b.addEventListener('click', f); return b
}

async function disegnaScheda () {
  const m = $('scheda'), x = stili.find((s) => s.riga.codice === scelto)
  if (!x) { m.replaceChildren(el('p', SOLO ? `${SOLO} non è più in bottega: chiudi la scheda o rimettilo dalla scheda «Bottega».` : 'Scegli uno stile a sinistra.', 'tenue')); return }
  const { riga: r, stile: s } = x
  const risolto = await azione<Risolto>('bottega.risolvi', { codice: r.codice, scelta })
  if (!risolto) return
  const testa = el('div', '', 'riga'), vers = el('select')
  vers.append(...r.versioni.map((v) => { const o = el('option', `v${v}`); o.value = String(v); o.selected = v === r.versione; return o }))
  vers.title = 'Versione in uso: le altre restano in archivio'
  vers.addEventListener('change', async () => { if (await azione('bottega.versione', { codice: r.codice, versione: Number(vers.value) })) { scelta = {}; await ricarica() } })
  testa.append(el('span', r.codice, 'tenue'), vers,
    r.stato === 'in_uso'
      ? bottone('Togli dalla bottega', async () => { if (await azione('bottega.togli', { codice: r.codice })) { avvisa(`${r.codice} tolto: resta in archivio, lo rimetti con un clic`, true); await ricarica() } })
      : bottone('Rimetti in bottega', async () => { if (await azione('bottega.rimetti', { codice: r.codice })) await ricarica() }))
  if (!SOLO) testa.append(bottone('Apri in una scheda', () => void chiama(() => window.bottega.apriInScheda(r.codice)), false, 'Lo stile da solo, in una scheda sua (Ctrl+Tab per passare da una all\'altra)'))
  const dec = el('p', `Deciso da ${s.decisione.chi} il ${s.decisione.quando.replace('T', ' ')}: «${s.decisione.frase}»`, 'tenue')
  const esempi = el('div', '', 'esempi')
  for (let n = 0; n < s.esempi.length; n++) { const u = await immagine(r.codice, r.versione, n); if (u) { const i = el('img'); i.src = u; i.alt = `Esempio ${n + 1}`; esempi.append(i) } }
  m.replaceChildren(el('h1', s.nome), testa, dec, el('p', `${s.produce === 'texture' ? 'Produce texture e scena da girare' : 'Produce un disegno da un angolo'}. ${s.requisiti.testo}`), esempi, matrioska(x, risolto), azioni(x))
}

function menu (nomi: string[], attuale: string, f: (v: string) => void, etichetta: string) {
  const s = el('select'); s.ariaLabel = etichetta
  s.append(...nomi.map((n) => { const o = el('option', n); o.selected = n === attuale; return o }))
  s.addEventListener('click', (e) => e.stopPropagation()); s.addEventListener('change', () => f(s.value)); return s
}

/** Stile → blocchi → voci, ognuno col suo profilo; i ritocchi si segnano col pallino. */
function matrioska (x: StileInBottega, r: Risolto) {
  const s = x.stile, sopra = scelta.profilo ?? s.profilo_iniziale ?? 'Valori di base'
  const fuori = el('details'); fuori.open = true
  const sm = el('summary'); sm.append(el('span', 'Impostazioni'), menu(x.profili, sopra, (v) => { scelta = { profilo: v }; void disegnaScheda() }, 'Profilo dello stile'))
  const dentro = el('div', '', 'dentro')
  for (const b of s.blocchi) {
    const d = el('details'); d.open = (scelta.blocchi?.[b.codice] !== undefined) || Object.keys(scelta.voci?.[b.codice] ?? {}).length > 0
    const bs = el('summary'); bs.append(el('span', b.nome), menu(x.profili, r.profili[b.codice], (v) => {
      scelta.blocchi = { ...scelta.blocchi, [b.codice]: v }; if (scelta.voci) delete scelta.voci[b.codice]; void disegnaScheda()
    }, `Profilo di ${b.nome}`))
    const dv = el('div', '', 'dentro')
    for (const v of b.voci) {
      const riga = el('div', '', 'voce'), id = `v-${b.codice}-${v.codice}`, lab = el('label', v.nome), cur = el('input'), out = el('output', String(r.valori[b.codice][v.codice]))
      lab.htmlFor = id; cur.id = id; cur.type = 'range'; cur.min = String(v.min); cur.max = String(v.max); cur.step = String(v.passo); cur.value = String(r.valori[b.codice][v.codice])
      riga.classList.toggle('ritoccata', r.ritoccate.includes(`${b.codice}.${v.codice}`))
      cur.addEventListener('input', () => { out.textContent = cur.value })
      cur.addEventListener('change', () => {
        const voci: Valori = { ...scelta.voci, [b.codice]: { ...scelta.voci?.[b.codice], [v.codice]: Number(cur.value) } }
        scelta = { ...scelta, voci }; void disegnaScheda()
      })
      riga.append(lab, cur, out); dv.append(riga)
    }
    d.append(bs, dv); dentro.append(d)
  }
  fuori.append(sm, dentro); return fuori
}

function azioni (x: StileInBottega) {
  const s = x.stile, riga = el('div', '', 'riga'), nome = el('input')
  nome.placeholder = 'Nome del profilo'; nome.maxLength = 60; nome.ariaLabel = 'Nome del profilo da salvare'
  riga.append(nome,
    bottone('Salva come profilo', async () => {
      const n = nome.value.trim(); if (!n) { nome.focus(); return }
      const ok = await azione('bottega.salvaProfilo', { codice: s.codice, nome: n, scelta, sovrascrivi: x.profili.includes(n) })
      if (ok) { avvisa(`Profilo «${n}» salvato`, true); scelta = { profilo: n }; await ricarica() }
    }),
    bottone('Torna al profilo', () => { scelta = { profilo: scelta.profilo }; void disegnaScheda() }))
  const sopra = scelta.profilo ?? s.profilo_iniziale ?? 'Valori di base'
  if (!PREDEFINITI.has(sopra) && !s.profili?.[sopra]) {
    const conferma = bottone(`Cancella «${sopra}»`, async () => {
      if (conferma.dataset.pronto !== '1') { conferma.dataset.pronto = '1'; conferma.textContent = 'Sicuro? Premi ancora'; return }
      if (await azione('bottega.cancellaProfilo', { codice: s.codice, nome: sopra })) { avvisa(`Profilo «${sopra}» cancellato: i valori restano nel registro`, true); scelta = {}; await ricarica() }
    })
    riga.append(conferma)
  }
  riga.append(bottone('Applica a un modello', () => {}, true, 'Arriva col prossimo pezzo della Bottega'))
  return riga
}

$('bAggiungi').addEventListener('click', async () => {
  const r = await chiama(() => window.bottega.scegliPacchetto())
  if (!r) return
  avvisa(r.giaDentro ? `${r.riga.codice} v${r.riga.versione} era già in bottega` : `${r.riga.codice} è in bottega`, true)
  esito(true, ''); scelto = r.riga.codice; scelta = {}; await ricarica(); void contaAnnulla()
})
$('bInArrivo').addEventListener('click', () => void chiama(() => window.bottega.apriInArrivo()))
$('bAnnulla').addEventListener('click', () => void annullaUltima())
$('bRipeti').addEventListener('click', () => void ripetiUltima())
// tasti comuni a tutti i banchi: Ctrl+Z annulla, Ctrl+Y e Ctrl+Maiusc+Z ripetono (non dentro un campo di testo)
document.addEventListener('keydown', (e) => {
  const dentroCampo = e.target instanceof HTMLInputElement && e.target.type !== 'range'
  if (!(e.ctrlKey || e.metaKey) || e.altKey || dentroCampo) return
  const k = e.key.toLowerCase()
  if (k === 'z' && !e.shiftKey) { e.preventDefault(); void annullaUltima() }
  else if (k === 'y' || (k === 'z' && e.shiftKey)) { e.preventDefault(); void ripetiUltima() }
})
// AVVISO DI CHIUSURA (Nico 22/12): prima di chiudere la scheda o la finestra, il conto di ciò che non è sul disco.
// Tutto il resto si salva da sé a ogni azione; restano i ritocchi ai cursori non salvati come profilo.
const ritocchi = () => Object.values(scelta.voci ?? {}).reduce((n, b) => n + Object.keys(b ?? {}).length, 0)
registraLavoroNonSalvato({
  conto: () => {
    const v: string[] = []
    const n = ritocchi(); if (n && scelto) v.push(n === 1 ? `1 ritocco ai cursori di ${scelto}` : `${n} ritocchi ai cursori di ${scelto}`)
    if (fallito) v.push(fallito)
    return v
  },
  // i ritocchi diventano un profilo col nome della data; un salvataggio fallito si riprova rileggendo
  salvaTutto: async () => {
    if (ritocchi() && scelto) {
      const nome = `Ritocchi del ${new Date().toLocaleString('it').replace(/:\d\d$/, '').replace(/\//g, '-')}`
      const s = stili.find((x) => x.riga.codice === scelto)
      if (await azione('bottega.salvaProfilo', { codice: scelto, nome, scelta, sovrascrivi: !!s?.profili.includes(nome) })) scelta = { profilo: nome }
    }
    if (fallito) await ricarica()
  },
})

// un'altra scheda ha cambiato catalogo o profili: si rilegge (la scelta in corso resta)
window.bottega.suCambiato(() => { void ricarica(); void contaAnnulla() })
void ricarica(); void contaAnnulla()
