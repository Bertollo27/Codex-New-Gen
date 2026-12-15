// LA FILIERA DEGLI EFFETTI SONORI (Nico 15/12/2026, regola RV8): un suono trovato con la ricerca non entra «così
// com'è» ma passa dagli stessi cinque passi di ogni asset (mattone «Importa asset»):
//   1 FONTE: il server lo richiede al servizio (non si fida della pagina), ricontrolla la licenza e traduce le parole
//     della fonte col dizionario dei sinonimi;
//   2 ANALISI TECNICA: l'analizzatore audio del programma misura il file scaricato (durata, LUFS, picco, silenzi ai
//     bordi, clipping, salto nel punto di ciclo); se non può (manca ffmpeg) restano i dati che la fonte stessa ha misurato
//     e il resto si scrive «non misurato», mai un esito inventato;
//   3 TAG: solo dalla lista chiusa, ognuno con la sua sicurezza (sotto 70 è un dubbio);
//   4 NOME E CODICE: nome NG «effetti-sonori/<categoria>/<nome>» e codice fisso dell'anagrafe comune;
//   5 REVISIONE: entra «in revisione», usabile subito, con i dubbi da guardare.
// Il file va in dati/librerie/effetti-sonori/<categoria>/<nome>.<est>, i passi accanto in <nome>.filiera.json.

import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs'
import { dirname, extname, join } from 'node:path'
import { Errore } from '../azioni/catalogo.ts'
import { connessioni, dettagli, type LuogoCentralino } from '../centralino/centralino.ts'
import type { Tecnica } from '../centralino/servizi.ts'
import * as a from './anagrafe.ts'
import { analizzaAudio } from './analisi-audio.ts'
import { fileAsset } from './spartiti.ts'
import type { Asset, EsitoPasso, RigaPasso } from '../../condiviso/tipi.ts'

const LIBRERIA = 'effetti-sonori'
const MASSIMO = 30_000_000
const ESTENSIONI = ['.mp3', '.ogg', '.oga', '.wav', '.flac', '.opus', '.m4a']

/** Le categorie (prima cartella del nome). */
export const CATEGORIE = ['porte', 'passi', 'fuoco', 'pioggia', 'vento', 'folla', 'taverna', 'spade', 'magia', 'animali', 'acqua', 'campane', 'varie'] as const
/** La LISTA CHIUSA dei tag degli effetti: il passo 3 sceglie solo da qui. */
export const LISTA_TAG = [
  ...CATEGORIE.filter((c) => c !== 'varie'),
  'interno', 'esterno', 'notte', 'giorno', 'legno', 'pietra', 'metallo', 'vetro', 'cigolio', 'colpo', 'lontano', 'vicino',
  'ciclo', 'evento singolo', 'tuono', 'mare', 'fiume', 'cavalli', 'cani', 'uccelli', 'battaglia', 'voci', 'risata', 'mercato',
] as const
type Tag = typeof LISTA_TAG[number]

/** Il DIZIONARIO DEI SINONIMI (passo 1): parole della fonte (inglese o italiano) → tag della lista chiusa. */
const SINONIMI: Record<string, Tag> = {
  door: 'porte', doors: 'porte', porta: 'porte', gate: 'porte', creak: 'cigolio', creaking: 'cigolio', squeak: 'cigolio', cigolio: 'cigolio',
  footstep: 'passi', footsteps: 'passi', steps: 'passi', walking: 'passi', walk: 'passi', passi: 'passi',
  fire: 'fuoco', fireplace: 'fuoco', campfire: 'fuoco', crackling: 'fuoco', flame: 'fuoco', torch: 'fuoco', fuoco: 'fuoco',
  rain: 'pioggia', raining: 'pioggia', drizzle: 'pioggia', pioggia: 'pioggia', thunder: 'tuono', storm: 'tuono', tuono: 'tuono',
  wind: 'vento', windy: 'vento', gust: 'vento', vento: 'vento',
  crowd: 'folla', people: 'folla', folla: 'folla', voices: 'voci', talking: 'voci', chatter: 'voci', laugh: 'risata', laughter: 'risata',
  tavern: 'taverna', pub: 'taverna', inn: 'taverna', bar: 'taverna', taverna: 'taverna', market: 'mercato', mercato: 'mercato',
  sword: 'spade', swords: 'spade', blade: 'spade', clash: 'spade', spada: 'spade', battle: 'battaglia', fight: 'battaglia', combat: 'battaglia',
  magic: 'magia', spell: 'magia', magical: 'magia', magia: 'magia',
  animal: 'animali', animals: 'animali', horse: 'cavalli', horses: 'cavalli', dog: 'cani', dogs: 'cani', bird: 'uccelli', birds: 'uccelli', birdsong: 'uccelli',
  water: 'acqua', acqua: 'acqua', sea: 'mare', ocean: 'mare', waves: 'mare', river: 'fiume', stream: 'fiume', creek: 'fiume',
  bell: 'campane', bells: 'campane', church: 'campane', campana: 'campane',
  indoor: 'interno', interior: 'interno', room: 'interno', outdoor: 'esterno', outside: 'esterno', exterior: 'esterno',
  night: 'notte', notte: 'notte', day: 'giorno', morning: 'giorno',
  wood: 'legno', wooden: 'legno', legno: 'legno', stone: 'pietra', pietra: 'pietra', metal: 'metallo', metallic: 'metallo', iron: 'metallo', glass: 'vetro',
  hit: 'colpo', impact: 'colpo', knock: 'colpo', slam: 'colpo', distant: 'lontano', far: 'lontano', close: 'vicino', closeup: 'vicino',
  loop: 'ciclo', loopable: 'ciclo', seamless: 'ciclo', ambience: 'ciclo', ambient: 'ciclo',
}
const parole = (t: string) => t.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').split(/[^a-z0-9]+/).filter(Boolean)
const SEGNO: Record<EsitoPasso, string> = { ok: '✓', dubbio: '?', no: '✗' }
const peggiore = (e: EsitoPasso[]): EsitoPasso => e.includes('no') ? 'no' : e.includes('dubbio') ? 'dubbio' : 'ok'
const num = (t: Tecnica, k: string) => typeof t[k] === 'number' ? t[k] as number : null

// ---------- i passi ----------
function passoFonte(r: { titolo: string; autore: string; licenza: string; fonte: string; tag: string[] }, servizio: string) {
  const trovati = new Map<Tag, { sicurezza: number; da: string }>()
  const metti = (t: Tag, p: number, da: string) => { if ((trovati.get(t)?.sicurezza ?? 0) < p) trovati.set(t, { sicurezza: p, da }) }
  // un tag della fonte che il dizionario conosce è sicuro; una parola del titolo un po' meno
  for (const t of r.tag) for (const w of parole(t)) if (SINONIMI[w]) metti(SINONIMI[w], parole(t).length === 1 ? 90 : 80, `tag «${t}»`)
  for (const w of parole(r.titolo)) if (SINONIMI[w]) metti(SINONIMI[w], 75, `titolo «${w}»`)
  const righe = [`${servizio}: «${r.titolo}» di ${r.autore || 'anonimo'}, licenza ${r.licenza} ricontrollata alla fonte`]
  righe.push(...[...trovati].map(([t, x]) => `${x.da} → ${t}`))
  if (!trovati.size) righe.push('nessuna parola della fonte è nel dizionario dei sinonimi')
  return { trovati, riga: { passo: 'fonte', esito: trovati.size ? 'ok' : 'dubbio', righe } satisfies RigaPasso }
}

/** Il passo 2 quando l'analizzatore non può: solo i dati che la fonte ha misurato. */
function analisiDellaFonte(t: Tecnica, perche: string): RigaPasso {
  const r: [EsitoPasso, string][] = []
  const durata = num(t, 'duration'), camp = num(t, 'samplerate'), canali = num(t, 'channels'), lufs = num(t, 'loudness')
  const silenzio = num(t, 'silence_rate'), inizio = num(t, 'start_time')
  if (durata === null) r.push(['dubbio', 'durata: la fonte non la dice'])
  else r.push(durata < 0.05 ? ['no', `durata ${durata.toFixed(2)} s: troppo corto`] : durata > 900 ? ['dubbio', `durata ${Math.round(durata)} s: molto lungo, pesa`] : ['ok', `durata ${durata.toFixed(1)} s`])
  if (camp !== null) r.push(camp >= 44100 ? ['ok', `campionamento ${camp} Hz`] : camp >= 22050 ? ['dubbio', `campionamento ${camp} Hz: un po' basso`] : ['no', `campionamento ${camp} Hz: troppo basso`])
  if (canali !== null) r.push(['ok', canali === 1 ? 'mono' : canali === 2 ? 'stereo' : `${canali} canali`])
  if (lufs !== null) r.push(lufs > -8 ? ['dubbio', `volume ${lufs.toFixed(1)} LUFS: molto forte, rischio di distorsione`] : lufs < -35 ? ['dubbio', `volume ${lufs.toFixed(1)} LUFS: molto basso`] : ['ok', `volume ${lufs.toFixed(1)} LUFS`])
  if (silenzio !== null) r.push(silenzio > 0.5 ? ['dubbio', `silenzio per il ${Math.round(silenzio * 100)}% del suono`] : ['ok', `silenzio ${Math.round(silenzio * 100)}%`])
  if (inizio !== null) r.push(inizio > 0.5 ? ['dubbio', `comincia dopo ${inizio.toFixed(1)} s di silenzio`] : ['ok', 'comincia subito'])
  if (typeof t.loopable === 'boolean') r.push(['ok', t.loopable ? 'si può mettere in ciclo' : 'non fatto per il ciclo'])
  // ciò che la fonte non misura resta da misurare: niente esiti inventati
  r.push(['dubbio', `l'analizzatore del programma non ha potuto misurare il file (${perche}): picco, silenzi ai bordi, clipping e ciclo non misurati`])
  return { passo: 'analisi', esito: peggiore(r.map((x) => x[0])), righe: r.map((x) => x[1]) }
}

function passoTag(trovati: Map<Tag, { sicurezza: number }>, categoria: string, t: Tecnica) {
  const tag = new Map([...trovati].map(([k, v]) => [k as string, v.sicurezza]))
  if (categoria !== 'varie') tag.set(categoria, 100) // la categoria l'ha scelta chi aggiunge
  if (t.single_event === true || t.single_event === 1) tag.set('evento singolo', 85)
  if (t.loopable === true) tag.set('ciclo', Math.max(tag.get('ciclo') ?? 0, 85))
  const ordinati = [...tag].map(([n, s]) => ({ tag: n, sicurezza: s })).sort((x, y) => y.sicurezza - x.sicurezza)
  const dubbi = ordinati.filter((x) => x.sicurezza < 70)
  return {
    tag: ordinati.map((x) => x.tag),
    riga: { passo: 'tag', esito: !ordinati.length || dubbi.length ? 'dubbio' : 'ok', righe: [ordinati.map((x) => `${x.tag} ${x.sicurezza}%`).join(' · ') || 'nessun tag della lista chiusa', ...dubbi.map((x) => `${x.tag}: poco sicuro`)] } satisfies RigaPasso,
  }
}

/** La categoria: quella scelta, o la prima della lista chiusa trovata dalla fonte, o «varie». */
function laCategoria(scelta: unknown, trovati: Map<Tag, unknown>): string {
  if (typeof scelta === 'string' && scelta && scelta !== 'varie') {
    if (!(CATEGORIE as readonly string[]).includes(scelta)) throw new Errore(`Categoria sconosciuta: ${scelta}`)
    return scelta
  }
  return CATEGORIE.find((c) => trovati.has(c as Tag)) ?? 'varie'
}

async function scarica(l: LuogoCentralino, file: string): Promise<Uint8Array> {
  if (!/^https?:\/\//.test(file)) return readFileSync(file)
  let r: Response
  try { r = await (l.fetch ?? fetch)(file, { headers: { 'user-agent': 'CodexNewGen/0.0.1' } }) } catch { throw new Errore('Il suono non si scarica: rete spenta?') }
  if (!r.ok) throw new Errore(`Il suono non si scarica: risponde ${r.status}`)
  const b = new Uint8Array(await r.arrayBuffer())
  if (b.length > MASSIMO) throw new Errore('Suono troppo grande (oltre 30 MB)')
  return b
}

/** Fa entrare un effetto sonoro trovato con la ricerca, passo per passo. Lo stesso suono non entra due volte. */
export async function archiviaEffetto(l: LuogoCentralino, d: Record<string, unknown>): Promise<{ asset: Asset; passi: RigaPasso[] }> {
  const codice = d.connessione
  if (!connessioni(l).find((x) => x.codice === codice)?.spine.includes('suoni')) throw new Errore('Questa connessione non serve i suoni')
  const { servizio, risultato: r, file, tecnica } = await dettagli(l, codice, String(d.id ?? ''), 'suoni')
  const lib = a.librerie(l.dati), fonte = `${servizio.id}:${r.id}`
  const gia = [...a.elenco(lib, { libreria: LIBRERIA }), ...a.elenco(lib, { libreria: LIBRERIA, stato: 'bocciato' })].find((x) => x.fonte === fonte)
  if (gia) throw new Errore(`Questo suono è già nella libreria (${gia.codice}${gia.revisione.stato === 'bocciato' ? ', bocciato' : ''})`)
  const estensione = (extname(file.replace(/[?#].*$/, '')).toLowerCase() || `.${String(tecnica.type ?? '')}`).replace('.oga', '.ogg')
  if (!ESTENSIONI.includes(estensione)) throw new Errore(`Non è un file audio che conosciamo: ${file}`)

  const f = passoFonte(r, servizio.nome)
  const categoria = laCategoria(d.categoria, f.trovati)
  const t = passoTag(f.trovati, categoria, tecnica)
  const byte = await scarica(l, file)
  const dati = {
    libreria: LIBRERIA, estensione: estensione.slice(1), origine: 'esterno', fonte, tag: t.tag,
    credito: { autore: r.autore || 'anonimo', titolo: r.titolo, fonte: r.fonte, licenza: r.licenza, urlLicenza: r.urlLicenza, servizio: servizio.nome, id: r.id },
  }
  // nome NG: categoria e titolo ripulito; se c'è già, l'autore, poi un numero
  const base = `${categoria}/${r.titolo.replace(/\.(wav|mp3|ogg|flac|aiff?)$/i, '') || 'senza titolo'}`
  let x: Asset | null = null
  for (const nome of [base, `${base} ${r.autore}`, ...[2, 3, 4, 5].map((n) => `${base} ${n}`)]) {
    try { x = a.registra(lib, { ...dati, nome }); break } catch (e) { if (!String((e as Error).message).startsWith('C\'è già')) throw e }
  }
  if (!x) throw new Errore(`Troppi effetti con il nome «${r.titolo}»`)
  const dove = join(l.dati, 'librerie', x.cartella, `${x.nome}.${x.estensione}`)
  mkdirSync(dirname(dove), { recursive: true })
  writeFileSync(dove, byte)
  let analisi: RigaPasso
  try {
    const m = await analizzaAudio(dove, { ciclo: tecnica.loopable === true || t.tag.includes('ciclo') })
    analisi = { passo: 'analisi', esito: m.esito, righe: m.righe.map((x) => `${SEGNO[x.esito]} ${x.testo}`) }
  } catch (e) { analisi = analisiDellaFonte(tecnica, (e as Error).message) }
  const passi: RigaPasso[] = [f.riga, analisi, t.riga,
    { passo: 'nome', esito: 'ok', righe: [`${x.cartella}/${x.nome}.${x.estensione}`, `codice fisso ${x.codice}: non cambia se lo rinomini o lo sposti`] }]
  const dubbi = passi.filter((p) => p.esito !== 'ok').length
  passi.push({ passo: 'revisione', esito: dubbi ? 'dubbio' : 'ok', righe: [`entra in revisione, usabile subito${dubbi ? `: ${dubbi} passi da guardare` : ''}`] })
  writeFileSync(join(dirname(dove), `${x.nome}.filiera.json`), JSON.stringify(passi, null, 1))
  return { asset: x, passi }
}

/** I passi della filiera di un asset, come sono stati scritti quando è entrato (vuoto se non ne ha). */
export function filiera(dati: string, x: Asset): RigaPasso[] {
  const f = fileAsset(dati, x)
  if (!f) return []
  const p = join(dirname(f), `${x.nome}.filiera.json`)
  return existsSync(p) ? JSON.parse(readFileSync(p, 'utf8')) as RigaPasso[] : []
}
