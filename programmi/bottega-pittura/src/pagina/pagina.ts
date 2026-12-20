// LA PAGINA della Bottega: disegna e chiama il programma per nome (window.bottega). Nessuna logica della Bottega e
// nessun salvataggio qui: i valori li calcola il programma (bottega.risolvi), la pagina tiene solo la scelta in corso.
import type { InArrivo, Risolto, Scelta, StileInBottega, Valori } from '../forme/stile.ts'
import type { PortaBottega, Risposta } from '../forme/pagina.ts'

declare global { interface Window { bottega: PortaBottega } }
const $ = <T extends HTMLElement = HTMLElement>(id: string) => document.getElementById(id) as T
const el = <K extends keyof HTMLElementTagNameMap>(tag: K, testo = '', classe = ''): HTMLElementTagNameMap[K] => {
  const e = document.createElement(tag); if (testo) e.textContent = testo; if (classe) e.className = classe; return e
}
const PREDEFINITI = new Set(['Valori di base', 'Spento'])
let stili: StileInBottega[] = [], scelto: string | null = null, scelta: Scelta = {}
const immagini = new Map<string, string>()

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
const azione = <T>(nome: string, dati?: unknown) => chiama(() => window.bottega.azione<T>(nome, dati))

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
  if (!x) { m.replaceChildren(el('p', 'Scegli uno stile a sinistra.', 'tenue')); return }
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
  scelto = r.riga.codice; scelta = {}; await ricarica()
})
$('bInArrivo').addEventListener('click', () => void chiama(() => window.bottega.apriInArrivo()))
void ricarica()
