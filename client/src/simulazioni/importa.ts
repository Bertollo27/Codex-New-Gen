// IMPORTA ASSET (Nico 15/12/2026, specs/009-importa-asset): il mattone comune con cui ogni editor fa entrare asset
// nella sua libreria. Si costruisce una SCHEDA DI VARIANTE alla volta (es. «Assi di legno»): gli asset vecchi di quella
// cosa passano dalla filiera (1 fonte coi sinonimi · 2 analisi tecnica della libreria · 3 tag da lista chiusa con la
// sicurezza · 4 nome NG e codice fisso · 5 revisione di Nico) ed entrano già nel formato di NG; quelli che restano
// fuori vanno nel censimento, col motivo, che servirà a impostare il pacchetto base.
// Per ora c'è la libreria delle superfici, con le texture A COLORI del Codex di prima (miniature in superfici/).
// SIMULAZIONE: ogni passo che Nico fissa va nel back e sparisce da qui.

import { simula, Errore, type Banco } from './catalogo.ts'
import vecchie from './superfici/vecchie.json' with { type: 'json' }
import type { Candidato, EsitoPasso, Importo, LibreriaImporto, PassoImporto, RigaPasso, SchedaVariante, TagProposto, VoceCensimento } from '../../../condiviso/tipi.ts'

type Vecchia = { id: string; nome: string; variante: string; stato: string; lusso: string; uso: string; scala: number; etichette: string[] | null; larghezza: number; altezza: number; trasparente_pct: number; colore_medio: number[]; phash: string }
type Stato = { schede: SchedaVariante[]; censimento: VoceCensimento[]; conta: number }

const PASSI: Importo['passi'] = [
  { passo: 'fonte', nome: 'Fonte', cosa: 'I dati vecchi tradotti negli assi della scheda con il dizionario dei sinonimi', automatico: true },
  { passo: 'analisi', nome: 'Analisi tecnica', cosa: 'Superfici: misura, buchi trasparenti, scala in metri, luce, doppioni', automatico: true },
  { passo: 'tag', nome: 'Tag', cosa: 'Scelti solo dalla lista chiusa, con la sicurezza (sotto 70 è un dubbio)', automatico: true },
  { passo: 'nome', nome: 'Nome e codice', cosa: 'Nome NG composto dai valori degli assi, cartella della scheda, codice fisso', automatico: true },
  { passo: 'revisione', nome: 'Revisione', cosa: 'Nico guarda la prova ripetuta, corregge, e decide: entra o fuori', automatico: false },
]
const LISTA_TAG = ['interno', 'esterno', 'casa', 'taverna', 'bottega', 'magazzino', 'nave', 'porto', 'tempio', 'nobile', 'povero', 'rovina', 'incendio']
const MOTIVI_FUORI = ['qualità bassa', 'doppione', 'giunture visibili', 'fuori stile', 'colore sbagliato', 'non serve al pacchetto']

// la prima scheda: assi e valori proposti (Nico li cambia dalla pagina)
const ASSI_LEGNO = [
  { nome: 'tinta', valori: ['miele', 'chiara', 'grigia', 'scura', 'rossiccia', 'azzurra dipinta', 'carbone'] },
  { nome: 'stato', valori: ['pulite', 'consumate', 'rotte'] },
  { nome: 'lusso', valori: ['povero', 'comune', 'lussuoso'] },
  { nome: 'taglio', valori: ['strette', 'larghe', 'ponte di nave'] },
  { nome: 'situazione', valori: ['asciutta', 'bagnata', 'innevata'] },
]
// il dizionario dei sinonimi (passo 1): parole dei nomi vecchi → valori degli assi
const SINONIMI: Record<string, [string, string]> = {
  miele: ['tinta', 'miele'], chiare: ['tinta', 'chiara'], lucide: ['tinta', 'chiara'], grigie: ['tinta', 'grigia'], scure: ['tinta', 'scura'],
  rossicce: ['tinta', 'rossiccia'], dipinte: ['tinta', 'azzurra dipinta'], bruciate: ['tinta', 'carbone'],
  larghe: ['taglio', 'larghe'], nave: ['taglio', 'ponte di nave'],
  pulito: ['stato', 'pulite'], consumato: ['stato', 'consumate'], rotto: ['stato', 'rotte'],
  povero: ['lusso', 'povero'], comune: ['lusso', 'comune'], lussuoso: ['lusso', 'lussuoso'],
}
// colori di riferimento delle tinte, quando il nome vecchio non la dice
const TINTE: Record<string, number[]> = { miele: [165, 109, 54], chiara: [195, 165, 125], grigia: [127, 116, 103], scura: [78, 52, 35], rossiccia: [140, 73, 39], 'azzurra dipinta': [104, 126, 131], carbone: [53, 49, 44] }
const BASE: Record<string, string> = { taglio: 'strette', situazione: 'asciutta' }

const NOMI_SCHEDA: Record<string, string> = { assi: 'Assi di legno' }
const nomeScheda = (g: string) => NOMI_SCHEDA[g] ?? g[0].toUpperCase() + g.slice(1)
const ridotto = (t: string) => t.normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '')
const ALFABETO = '0123456789ABCDEFGHJKMNPQRSTVWXYZ'
const codice = (tipo: string, n: number) => `${tipo}-${[3, 2, 1, 0].map((i) => ALFABETO[Math.floor(n / 32 ** i) % 32]).join('')}`
const peggiore = (e: EsitoPasso[]): EsitoPasso => e.includes('no') ? 'no' : e.includes('dubbio') ? 'dubbio' : 'ok'
const distanza = (a: string, b: string) => [...a].reduce((s, c, i) => { let x = parseInt(c, 16) ^ parseInt(b[i], 16), n = 0; while (x) { n += x & 1; x >>= 1 } return s + n }, 0)

async function leggi(b: Banco): Promise<Stato> { return (await b.leggi('importa') as Stato | null) ?? { schede: [], censimento: [], conta: 0 } }
function vista(s: Stato, libreria: LibreriaImporto): Importo {
  // la scheda aperta, o l'ultima chiusa da riguardare
  const scheda = s.schede.find((x) => !x.chiusa) ?? s.schede.at(-1) ?? null
  return {
    libreria, passi: PASSI, listaTag: LISTA_TAG, motiviFuori: MOTIVI_FUORI, censimento: s.censimento, scheda,
    schede: vecchie.gruppi.map(([g, n]) => {
      const sc = s.schede.find((x) => x.nome === nomeScheda(g as string))
      return { codice: sc?.codice ?? null, nome: nomeScheda(g as string), candidati: n as number, stato: !sc ? 'da fare' : sc.chiusa ? 'chiusa' : 'in corso' }
    }),
  }
}
async function fatto(b: Banco, s: Stato, libreria: LibreriaImporto) { await b.scrivi('importa', s); return vista(s, libreria) }

const oggetto = (d: unknown) => (d && typeof d === 'object' ? d : {}) as Record<string, unknown>
function libreriaDi(d: Record<string, unknown>): LibreriaImporto {
  if (d.libreria !== 'superfici') throw new Errore('Per ora si importa solo nella libreria delle superfici')
  return 'superfici'
}
function aperta(s: Stato): SchedaVariante {
  const sc = s.schede.find((x) => !x.chiusa)
  if (!sc) throw new Errore('Nessuna scheda aperta: aprine una dall\'elenco')
  return sc
}
function candidato(sc: SchedaVariante, id: unknown): Candidato {
  const c = sc.candidati.find((x) => x.id === id)
  if (!c) throw new Errore('Asset sconosciuto in questa scheda')
  return c
}
const riga = (c: Candidato, r: RigaPasso) => { c.passi = [...c.passi.filter((x) => x.passo !== r.passo), r] }

// ---------- i passi automatici ----------
function fonte(sc: SchedaVariante, c: Candidato, v: Vecchia) {
  const righe: string[] = [], valori: Record<string, string> = {}
  for (const parola of [...v.variante.split(/\s+/), v.stato, v.lusso]) {
    const s = SINONIMI[parola]
    if (s && sc.assi.some((a) => a.nome === s[0] && a.valori.includes(s[1])) && !valori[s[0]]) { valori[s[0]] = s[1]; righe.push(`«${parola}» → ${s[0]}: ${s[1]}`) }
  }
  let esito: EsitoPasso = 'ok'
  for (const a of sc.assi) {
    if (valori[a.nome]) continue
    if (a.nome === 'tinta') {
      const [r, g, b] = v.colore_medio
      const piu = Object.entries(TINTE).filter(([t]) => a.valori.includes(t)).sort(([, x], [, y]) => Math.hypot(x[0] - r, x[1] - g, x[2] - b) - Math.hypot(y[0] - r, y[1] - g, y[2] - b))[0]
      if (piu) { valori.tinta = piu[0]; righe.push(`tinta dal colore medio: ${piu[0]} (da guardare)`); esito = 'dubbio'; continue }
    }
    if (BASE[a.nome] && a.valori.includes(BASE[a.nome])) { valori[a.nome] = BASE[a.nome]; righe.push(`${a.nome}: ${BASE[a.nome]} (valore di base)`); continue }
    righe.push(`${a.nome}: nessuna parola lo dice`); esito = 'dubbio'
  }
  c.valori = valori
  c.dati = { ...c.dati, scala: `${v.scala * 1.5} m × ${v.scala * 1.5} m` }
  riga(c, { passo: 'fonte', esito, righe })
}
function analisi(sc: SchedaVariante, c: Candidato, v: Vecchia) {
  const r: [EsitoPasso, string][] = []
  r.push(v.larghezza >= 1024 ? ['ok', `${v.larghezza}×${v.altezza} px`] : ['no', `troppo piccola: ${v.larghezza}×${v.altezza} px`])
  r.push(v.trasparente_pct > 0 ? ['no', `buchi trasparenti: ${v.trasparente_pct}%`] : ['ok', 'nessun buco trasparente'])
  r.push(['ok', `una tessera copre ${v.scala * 1.5} m × ${v.scala * 1.5} m`])
  const [R, G, B] = v.colore_medio, luce = Math.round(0.3 * R + 0.59 * G + 0.11 * B)
  r.push(luce < 60 ? ['dubbio', `molto scura (luce ${luce}): di notte al tavolo si perde, prova a schiarirla`] : ['ok', `luce ${luce}`])
  for (const o of sc.candidati) {
    if (o.id === c.id) continue
    const d = distanza(v.phash, String(o.dati.impronta))
    if (o.gruppo === c.gruppo) r.push(['ok', `alternativa di ${o.nomeVecchio}: stessa variante, serve a non ripetere la tessera`])
    else if (d <= 12) r.push(['dubbio', `somiglia molto a ${o.nomeVecchio}: doppione?`])
  }
  r.push(['ok', 'giunture: guardale nella prova ripetuta'])
  riga(c, { passo: 'analisi', esito: peggiore(r.map((x) => x[0])), righe: r.map((x) => x[1]) })
}
function tag(c: Candidato, v: Vecchia) {
  const t = new Map<string, number>()
  const metti = (n: string, p: number) => { if (LISTA_TAG.includes(n) && (t.get(n) ?? 0) < p) t.set(n, p) }
  if (v.uso) metti(v.uso, 95)
  for (const e of v.etichette ?? []) metti(e, 90)
  if (c.valori.taglio === 'ponte di nave') { metti('nave', 85); metti('porto', 60) }
  if (c.valori.lusso === 'lussuoso') metti('nobile', 80)
  if (c.valori.lusso === 'povero') metti('povero', 80)
  if (c.valori.stato === 'rotte') metti('rovina', 65)
  if (c.valori.tinta === 'carbone') metti('incendio', 75)
  c.tag = [...t].map(([n, p]): TagProposto => ({ tag: n, sicurezza: p })).sort((a, b) => b.sicurezza - a.sicurezza)
  const dubbi = c.tag.filter((x) => x.sicurezza < 70)
  riga(c, { passo: 'tag', esito: dubbi.length ? 'dubbio' : 'ok', righe: [c.tag.map((x) => `${x.tag} ${x.sicurezza}%`).join(' · '), ...dubbi.map((x) => `${x.tag}: poco sicuro`)] })
}
function nomi(s: Stato, sc: SchedaVariante) {
  const visti = new Map<string, number>()
  for (const c of sc.candidati) {
    const parti = sc.assi.filter((a) => c.valori[a.nome] && c.valori[a.nome] !== BASE[a.nome]).map((a) => ridotto(c.valori[a.nome]))
    const radice = parti.join('-') || 'base', n = visti.get(radice) ?? 0
    visti.set(radice, n + 1)
    c.nome = `${radice}-${'abcdefghij'[n]}`
    c.codice ??= codice('su', ++s.conta)
    riga(c, { passo: 'nome', esito: 'ok', righe: [`${sc.cartella}/${c.nome}`, `codice fisso ${c.codice}: non cambia se lo rinomini o lo sposti`] })
  }
}
const vecchia = (id: string) => (vecchie.assi as Vecchia[]).find((v) => v.id === id)!

simula({
  nome: 'importa.leggi', area: 'Importa asset', descrizione: 'La filiera, le schede di variante da fare, la scheda aperta e il censimento: { libreria }',
  esegui: async (b, d) => vista(await leggi(b), libreriaDi(oggetto(d))),
})
simula({
  nome: 'importa.apri', area: 'Importa asset', descrizione: 'Apre la scheda di variante di una cosa e ci mette dentro gli asset vecchi: { libreria, nome }',
  esegui: async (b, d) => {
    const x = oggetto(d), lib = libreriaDi(x), s = await leggi(b)
    if (s.schede.some((sc) => !sc.chiusa)) throw new Errore('Chiudi prima la scheda aperta: si fa una scheda alla volta')
    if (x.nome !== 'Assi di legno') throw new Errore(`Le texture di «${String(x.nome)}» non sono ancora nel banco di prova: per ora c'è solo «Assi di legno»`)
    if (s.schede.some((sc) => sc.nome === x.nome)) throw new Errore('Questa scheda è già chiusa')
    const sc: SchedaVariante = {
      codice: codice('sv', ++s.conta), nome: 'Assi di legno', cartella: `superfici/${ridotto('Assi di legno')}`, assi: structuredClone(ASSI_LEGNO), passiFatti: [], chiusa: false,
      candidati: (vecchie.assi as Vecchia[]).map((v): Candidato => ({
        id: v.id, nomeVecchio: v.nome, gruppo: v.variante, anteprima: new URL(`./superfici/${v.id}.webp`, import.meta.url).href,
        dati: { 'stato vecchio': v.stato, 'lusso vecchio': v.lusso, uso: v.uso, misura: `${v.larghezza}×${v.altezza}`, impronta: v.phash },
        valori: {}, tag: [], nome: '', codice: null, passi: [], correzione: { luce: 100, contrasto: 100, saturazione: 100 }, decisione: null, motivo: '',
      })),
    }
    s.schede.push(sc)
    return fatto(b, s, lib)
  },
})
simula({
  nome: 'importa.passo', area: 'Importa asset', descrizione: 'Fa un passo automatico della filiera su tutti gli asset della scheda aperta, in ordine: { libreria, passo }',
  esegui: async (b, d) => {
    const x = oggetto(d), lib = libreriaDi(x), s = await leggi(b), sc = aperta(s)
    const i = PASSI.findIndex((p) => p.passo === x.passo)
    if (i < 0) throw new Errore('Passo sconosciuto')
    if (!PASSI[i].automatico) throw new Errore('La revisione la fai tu, asset per asset')
    const prima = PASSI.slice(0, i).find((p) => !sc.passiFatti.includes(p.passo))
    if (prima) throw new Errore(`Prima il passo «${prima.nome}»`)
    const passo = x.passo as PassoImporto
    if (passo === 'nome') nomi(s, sc)
    else for (const c of sc.candidati) {
      const v = vecchia(c.id)
      if (passo === 'fonte') fonte(sc, c, v); else if (passo === 'analisi') analisi(sc, c, v); else tag(c, v)
    }
    // rifare un passo chiede di rifare quelli dopo (le decisioni di Nico restano)
    sc.passiFatti = PASSI.slice(0, i + 1).map((p) => p.passo)
    if (passo === 'nome' && sc.candidati.every((c) => c.decisione)) sc.passiFatti.push('revisione')
    return fatto(b, s, lib)
  },
})
simula({
  nome: 'importa.modifica', area: 'Importa asset', descrizione: 'Nico corregge un asset: valori degli assi, tag, correzione di luce, contrasto e saturazione: { libreria, id, valori?, tag?, correzione? }',
  esegui: async (b, d) => {
    const x = oggetto(d), lib = libreriaDi(x), s = await leggi(b), sc = aperta(s), c = candidato(sc, x.id)
    if (x.valori && typeof x.valori === 'object') for (const [k, v] of Object.entries(x.valori as Record<string, unknown>)) {
      if (!sc.assi.some((a) => a.nome === k && a.valori.includes(String(v)))) throw new Errore(`«${String(v)}» non è un valore dell'asse ${k}`)
      c.valori[k] = String(v)
    }
    if (Array.isArray(x.tag)) {
      const t = x.tag.map(String).filter((n) => LISTA_TAG.includes(n))
      c.tag = t.map((n) => ({ tag: n, sicurezza: c.tag.find((y) => y.tag === n)?.sicurezza ?? 100 }))
    }
    if (x.correzione && typeof x.correzione === 'object') {
      const k = x.correzione as Record<string, unknown>, p = (v: unknown, base: number) => typeof v === 'number' && Number.isFinite(v) ? Math.min(160, Math.max(40, Math.round(v))) : base
      c.correzione = { luce: p(k.luce, c.correzione.luce), contrasto: p(k.contrasto, c.correzione.contrasto), saturazione: p(k.saturazione, c.correzione.saturazione) }
    }
    if (sc.passiFatti.includes('nome')) nomi(s, sc)
    return fatto(b, s, lib)
  },
})
simula({
  nome: 'importa.decidi', area: 'Importa asset', descrizione: 'La revisione di Nico su un asset: entra nella scheda o resta fuori col motivo (va nel censimento): { libreria, id, decisione, motivo? }',
  esegui: async (b, d) => {
    const x = oggetto(d), lib = libreriaDi(x), s = await leggi(b), sc = aperta(s), c = candidato(sc, x.id)
    if (!sc.passiFatti.includes('nome')) throw new Errore('Prima i passi automatici, fino a «Nome e codice»')
    if (x.decisione === 'entra') { c.decisione = 'entra'; c.motivo = '' }
    else if (x.decisione === 'fuori') {
      if (!MOTIVI_FUORI.includes(String(x.motivo))) throw new Errore('Scegli il motivo: serve al censimento')
      c.decisione = 'fuori'; c.motivo = String(x.motivo)
    } else if (x.decisione === null) { c.decisione = null; c.motivo = '' }
    else throw new Errore('La decisione è «entra» o «fuori»')
    riga(c, { passo: 'revisione', esito: c.decisione === 'fuori' ? 'no' : 'ok', righe: c.decisione ? [c.decisione === 'entra' ? 'entra nella scheda' : `fuori: ${c.motivo}`] : [] })
    if (!c.decisione) c.passi = c.passi.filter((p) => p.passo !== 'revisione')
    sc.passiFatti = sc.passiFatti.filter((p) => p !== 'revisione')
    if (sc.candidati.every((y) => y.decisione)) sc.passiFatti.push('revisione')
    return fatto(b, s, lib)
  },
})
simula({
  nome: 'importa.asse', area: 'Importa asset', descrizione: 'Cambia gli assi della scheda di variante aperta (valori vuoti = toglie l\'asse): { libreria, nome, valori }',
  esegui: async (b, d) => {
    const x = oggetto(d), lib = libreriaDi(x), s = await leggi(b), sc = aperta(s)
    const nome = ridotto(String(x.nome ?? '')).replace(/-/g, ' ')
    if (!nome) throw new Errore('Dai un nome all\'asse')
    const valori = [...new Set((Array.isArray(x.valori) ? x.valori : []).map((v) => String(v).trim().toLowerCase()).filter(Boolean))].slice(0, 20)
    const a = sc.assi.find((y) => y.nome === nome)
    if (!valori.length) sc.assi = sc.assi.filter((y) => y.nome !== nome)
    else if (a) a.valori = valori
    else sc.assi.push({ nome, valori })
    for (const c of sc.candidati) if (c.valori[nome] && !valori.includes(c.valori[nome])) delete c.valori[nome]
    if (sc.passiFatti.includes('nome')) nomi(s, sc)
    return fatto(b, s, lib)
  },
})
simula({
  nome: 'importa.chiudi', area: 'Importa asset', descrizione: 'Chiude la scheda aperta: chi entra resta come variante col suo codice, chi è fuori va nel censimento: { libreria }',
  esegui: async (b, d) => {
    const x = oggetto(d), lib = libreriaDi(x), s = await leggi(b), sc = aperta(s)
    const manca = sc.candidati.filter((c) => !c.decisione).length
    if (manca) throw new Errore(`Mancano ${manca} decisioni`)
    s.censimento.push(...sc.candidati.filter((c) => c.decisione === 'fuori').map((c) => ({ id: c.id, nome: c.nomeVecchio, scheda: sc.nome, motivo: c.motivo })))
    sc.chiusa = true
    return fatto(b, s, lib)
  },
})
