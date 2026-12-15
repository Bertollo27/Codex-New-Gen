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
import type { Asset, EsitoPasso, Licenza, RigaPasso } from '../../condiviso/tipi.ts'

const LIBRERIA = 'effetti-sonori'
const MASSIMO = 30_000_000
const ESTENSIONI = ['.mp3', '.ogg', '.oga', '.wav', '.flac', '.opus', '.m4a']

/** Le categorie (prima cartella del nome). */
/** La LISTA CHIUSA dei tag degli effetti, a FACCETTE (Nico 15/12: le scelte erano troppo strette). Il passo 3 sceglie
 *  solo da qui; la prima faccetta («cosa») dà anche la cartella. Ogni tag sta in una faccetta sola. */
export const FACCETTE_EFFETTI: Record<string, readonly string[]> = {
  cosa: ['porte', 'passi', 'fuoco', 'pioggia', 'vento', 'folla', 'taverna', 'spade', 'armi', 'magia', 'animali', 'mostri', 'acqua', 'campane', 'meccanismi', 'oggetti', 'ambiente'],
  luogo: ['interno', 'esterno', 'città', 'villaggio', 'mercato', 'porto', 'castello', 'tempio', 'bosco', 'montagna', 'grotta', 'dungeon', 'mare', 'fiume', 'palude', 'deserto', 'campagna'],
  materiale: ['legno', 'pietra', 'metallo', 'vetro', 'stoffa', 'cuoio', 'terra', 'ghiaccio', 'ossa', 'carta'],
  gesto: ['cigolio', 'colpo', 'apre', 'chiude', 'rompe', 'cade', 'trascina', 'gocciola', 'crepita', 'esplode', 'lancio', 'battaglia'],
  creature: ['cavalli', 'cani', 'lupi', 'gatti', 'uccelli', 'gabbiani', 'corvi', 'insetti', 'rane', 'draghi', 'non morti'],
  voci: ['voci', 'risata', 'grido', 'sussurro', 'coro', 'bambini'],
  tempo: ['tuono', 'temporale', 'neve', 'notte', 'giorno', 'alba'],
  distanza: ['lontano', 'vicino'],
  forma: ['ciclo', 'evento singolo'],
  umore: ['calmo', 'allegro', 'inquietante', 'teso', 'solenne'],
}
export const CATEGORIE = [...FACCETTE_EFFETTI.cosa, 'varie']
export const LISTA_TAG = Object.values(FACCETTE_EFFETTI).flat()

/** Il DIZIONARIO DEI SINONIMI (passo 1): parole della fonte (inglese o italiano) → tag della lista chiusa. */
const SINONIMI: Record<string, string> = {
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
  indoor: 'interno', interior: 'interno', room: 'interno', outdoor: 'esterno', outside: 'esterno', exterior: 'esterno', closeup: 'vicino',
  night: 'notte', notte: 'notte', day: 'giorno', morning: 'giorno',
  wood: 'legno', wooden: 'legno', legno: 'legno', stone: 'pietra', pietra: 'pietra', metal: 'metallo', metallic: 'metallo', iron: 'metallo', glass: 'vetro',
  hit: 'colpo', impact: 'colpo', knock: 'colpo', slam: 'colpo', distant: 'lontano', far: 'lontano',
  loop: 'ciclo', loopable: 'ciclo', seamless: 'ciclo', ambience: 'ambiente', ambient: 'ambiente', atmosphere: 'ambiente', background: 'ambiente', sottofondo: 'ambiente', sottofondi: 'ambiente',
  arrow: 'armi', bow: 'armi', axe: 'armi', shield: 'armi', monster: 'mostri', growl: 'mostri', roar: 'mostri', creature: 'mostri',
  mechanism: 'meccanismi', gear: 'meccanismi', chain: 'meccanismi', chains: 'meccanismi', lever: 'meccanismi', trap: 'meccanismi', mill: 'meccanismi',
  coins: 'oggetti', coin: 'oggetti', book: 'oggetti', pages: 'carta', paper: 'carta', bottle: 'vetro', cloth: 'stoffa', leather: 'cuoio', dirt: 'terra', mud: 'terra', ice: 'ghiaccio', bone: 'ossa', bones: 'ossa',
  city: 'città', town: 'città', village: 'villaggio', harbour: 'porto', harbor: 'porto', port: 'porto', docks: 'porto', castle: 'castello', temple: 'tempio',
  forest: 'bosco', woods: 'bosco', mountain: 'montagna', cave: 'grotta', dungeon: 'dungeon', swamp: 'palude', marsh: 'palude', desert: 'deserto', countryside: 'campagna', farm: 'campagna',
  open: 'apre', opening: 'apre', close: 'chiude', closing: 'chiude', break: 'rompe', breaking: 'rompe', shatter: 'rompe', fall: 'cade', falling: 'cade', drag: 'trascina', drip: 'gocciola', dripping: 'gocciola',
  crackle: 'crepita', explosion: 'esplode', explode: 'esplode', throw: 'lancio', wolf: 'lupi', wolves: 'lupi', howl: 'lupi', cat: 'gatti', seagull: 'gabbiani', seagulls: 'gabbiani', gulls: 'gabbiani', gabbiani: 'gabbiani',
  crow: 'corvi', crows: 'corvi', raven: 'corvi', insects: 'insetti', crickets: 'insetti', frogs: 'rane', frog: 'rane', dragon: 'draghi', zombie: 'non morti', ghost: 'non morti', undead: 'non morti',
  scream: 'grido', shout: 'grido', whisper: 'sussurro', choir: 'coro', children: 'bambini', kids: 'bambini',
  snow: 'neve', thunderstorm: 'temporale', dawn: 'alba', calm: 'calmo', peaceful: 'calmo', happy: 'allegro', eerie: 'inquietante', creepy: 'inquietante', scary: 'inquietante', tense: 'teso', solemn: 'solenne',
}

/** I BRANI (musica registrata per i momenti clou, Nico 15/12): categorie per umore, lista chiusa, sinonimi. */
export const FACCETTE_BRANI: Record<string, readonly string[]> = {
  umore: ['battaglia', 'taverna', 'mistero', 'festa', 'sacro', 'viaggio', 'tensione', 'calmo', 'triste', 'epico', 'orrore', 'vittoria', 'solenne', 'romantico'],
  luogo: ['dungeon', 'bosco', 'città', 'villaggio', 'castello', 'corte', 'mare', 'montagna', 'deserto', 'campagna'],
  strumenti: ['orchestra', 'coro', 'voce', 'liuto', 'arpa', 'flauto', 'violino', 'ghironda', 'cornamusa', 'organo', 'percussioni'],
  stile: ['medievale', 'celtico', 'rinascimentale', 'orientale', 'folk', 'cinematografico', 'atmosferico'],
  tempo: ['lento', 'medio', 'veloce'],
  forma: ['ciclo', 'notte'],
}
export const CATEGORIE_BRANI = [...FACCETTE_BRANI.umore, 'varie']
export const LISTA_TAG_BRANI = Object.values(FACCETTE_BRANI).flat()
const SINONIMI_BRANI: Record<string, string> = {
  battle: 'battaglia', combat: 'battaglia', fight: 'battaglia', war: 'battaglia', action: 'battaglia', boss: 'battaglia',
  tavern: 'taverna', pub: 'taverna', inn: 'taverna', drinking: 'taverna', taverna: 'taverna',
  mystery: 'mistero', mysterious: 'mistero', dark: 'mistero', eerie: 'mistero', creepy: 'mistero', mistero: 'mistero',
  happy: 'festa', festive: 'festa', celebration: 'festa', dance: 'festa', feast: 'festa', festival: 'festa', jig: 'festa',
  sacred: 'sacro', church: 'sacro', choir: 'coro', chant: 'sacro', hymn: 'sacro', temple: 'sacro', monastery: 'sacro',
  adventure: 'viaggio', exploration: 'viaggio', travel: 'viaggio', journey: 'viaggio', overworld: 'viaggio',
  tension: 'tensione', suspense: 'tensione', tense: 'tensione', danger: 'tensione', chase: 'tensione',
  calm: 'calmo', peaceful: 'calmo', relaxing: 'calmo', gentle: 'calmo', ambient: 'atmosferico', ambience: 'atmosferico',
  sad: 'triste', melancholy: 'triste', melancholic: 'triste', sorrow: 'triste', lament: 'triste', funeral: 'triste',
  medieval: 'medievale', renaissance: 'rinascimentale', celtic: 'celtico', epic: 'epico', heroic: 'epico', orchestral: 'orchestra', orchestra: 'orchestra',
  lute: 'liuto', flute: 'flauto', drums: 'percussioni', percussion: 'percussioni', slow: 'lento', moderate: 'medio', fast: 'veloce', loop: 'ciclo', night: 'notte',
  dungeon: 'dungeon', cave: 'dungeon', forest: 'bosco', woods: 'bosco', city: 'città', town: 'città', village: 'villaggio',
  castle: 'castello', court: 'corte', royal: 'corte', sea: 'mare', pirate: 'mare', mountain: 'montagna', desert: 'deserto', countryside: 'campagna', pastoral: 'campagna',
  harp: 'arpa', violin: 'violino', fiddle: 'violino', 'hurdy': 'ghironda', bagpipe: 'cornamusa', bagpipes: 'cornamusa', organ: 'organo', vocal: 'voce', voice: 'voce',
  oriental: 'orientale', arabic: 'orientale', folk: 'folk', cinematic: 'cinematografico', film: 'cinematografico', atmospheric: 'atmosferico',
  horror: 'orrore', victory: 'vittoria', triumph: 'vittoria', fanfare: 'vittoria', solemn: 'solenne', majestic: 'solenne', love: 'romantico', romantic: 'romantico',
}
interface TipoAudio { libreria: string; nome: string; faccette: Record<string, readonly string[]>; categorie: readonly string[]; listaTag: readonly string[]; sinonimi: Record<string, string> }
export const TIPI_AUDIO: Record<'effetto' | 'brano', TipoAudio> = {
  effetto: { libreria: 'effetti-sonori', nome: 'effetto', faccette: FACCETTE_EFFETTI, categorie: CATEGORIE, listaTag: LISTA_TAG, sinonimi: SINONIMI },
  brano: { libreria: 'brani', nome: 'brano', faccette: FACCETTE_BRANI, categorie: CATEGORIE_BRANI, listaTag: LISTA_TAG_BRANI, sinonimi: SINONIMI_BRANI },
}
const parole = (t: string) => t.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').split(/[^a-z0-9]+/).filter(Boolean)
const SEGNO: Record<EsitoPasso, string> = { ok: '✓', dubbio: '?', no: '✗' }
const peggiore = (e: EsitoPasso[]): EsitoPasso => e.includes('no') ? 'no' : e.includes('dubbio') ? 'dubbio' : 'ok'
const num = (t: Tecnica, k: string) => typeof t[k] === 'number' ? t[k] as number : null

// ---------- i passi ----------
function passoFonte(r: { titolo: string; autore: string; licenza: string; fonte: string; tag: string[] }, servizio: string, tipo: TipoAudio) {
  const SINONIMI = tipo.sinonimi
  const trovati = new Map<string, { sicurezza: number; da: string }>()
  const metti = (t: string, p: number, da: string) => { if ((trovati.get(t)?.sicurezza ?? 0) < p) trovati.set(t, { sicurezza: p, da }) }
  // un tag della fonte che il dizionario conosce è sicuro; una parola del titolo un po' meno
  // la parola è già un tag della lista (titoli in italiano) o il dizionario la conosce; hasOwn: niente «constructor» & co.
  const tagDi = (w: string) => tipo.listaTag.includes(w) ? w : Object.hasOwn(SINONIMI, w) ? SINONIMI[w] : null
  for (const t of r.tag) for (const w of parole(t)) { const g = tagDi(w); if (g) metti(g, parole(t).length === 1 ? 90 : 80, `tag «${t}»`) }
  for (const w of parole(r.titolo)) { const g = tagDi(w); if (g) metti(g, 75, `titolo «${w}»`) }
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

/** I tag che la filiera automatica dà dalla fonte, con la sicurezza: la pagina di revisione li mostra per fascia. */
export function tagAutomatici(tipoNome: 'effetto' | 'brano', r: { titolo: string; tag: string[] }, t: Tecnica = {}): { tag: string; sicurezza: number }[] {
  const tipo = TIPI_AUDIO[tipoNome]
  const f = passoFonte({ ...r, autore: '', licenza: '', fonte: '' }, '', tipo)
  return passoTag(f.trovati, laCategoria(null, f.trovati, tipo), t, tipo).ordinati
}

/** La revisione dei tag (Nico 15/12): la filiera gira sempre da sola; quello che Nico sceglie dopo è un passaggio di
 *  revisione sopra il suo esito, solo dalla lista chiusa, e resta scritto nel passo dei tag (confermati, tolti, aggiunti). */
function rivedi(auto: { tag: string; sicurezza: number }[], scelti: unknown, tipo: TipoAudio): { tag: string[]; righe: string[] } | null {
  if (!Array.isArray(scelti)) return null
  const fuori = scelti.filter((x) => !tipo.listaTag.includes(String(x)))
  if (fuori.length) throw new Errore(`Tag fuori dalla lista dei ${tipo.nome === 'brano' ? 'brani' : 'effetti'}: ${fuori.join(', ')}`)
  const finali = [...new Set(scelti.map(String))], prima = auto.map((x) => x.tag)
  const confermati = prima.filter((k) => finali.includes(k)), tolti = prima.filter((k) => !finali.includes(k)), aggiunti = finali.filter((k) => !prima.includes(k))
  return { tag: [...confermati, ...aggiunti], righe: [`revisione: ${confermati.length ? `confermati ${confermati.join(', ')}` : 'nessuno confermato'}${tolti.length ? ` · tolti ${tolti.join(', ')}` : ''}${aggiunti.length ? ` · aggiunti ${aggiunti.join(', ')}` : ''}`] }
}

function passoTag(trovati: Map<string, { sicurezza: number }>, categoria: string, t: Tecnica, tipo: TipoAudio) {
  const tag = new Map([...trovati].map(([k, v]) => [k as string, v.sicurezza]))
  if (categoria !== 'varie') tag.set(categoria, Math.max(tag.get(categoria) ?? 0, trovati.has(categoria) ? 0 : 100)) // scelta da chi aggiunge, o trovata dalla fonte
  if (tipo.listaTag.includes('evento singolo') && (t.single_event === true || t.single_event === 1)) tag.set('evento singolo', 85)
  if (t.loopable === true) tag.set('ciclo', Math.max(tag.get('ciclo') ?? 0, 85))
  const ordinati = [...tag].map(([n, s]) => ({ tag: n, sicurezza: s })).sort((x, y) => y.sicurezza - x.sicurezza)
  const dubbi = ordinati.filter((x) => x.sicurezza < 70)
  return {
    ordinati, tag: ordinati.map((x) => x.tag),
    riga: { passo: 'tag', esito: !ordinati.length || dubbi.length ? 'dubbio' : 'ok', righe: [ordinati.map((x) => `${x.tag} ${x.sicurezza}%`).join(' · ') || 'nessun tag della lista chiusa', ...dubbi.map((x) => `${x.tag}: poco sicuro`)] } as RigaPasso,
  }
}

/** La categoria: quella scelta, o la prima della lista chiusa trovata dalla fonte, o «varie». */
function laCategoria(scelta: unknown, trovati: Map<string, unknown>, tipo: TipoAudio): string {
  if (typeof scelta === 'string' && scelta && scelta !== 'varie') {
    if (!tipo.categorie.includes(scelta)) throw new Errore(`Categoria sconosciuta: ${scelta}`)
    return scelta
  }
  return tipo.categorie.find((c) => trovati.has(c)) ?? 'varie'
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

export interface VoceAudio { fonte: string; servizio: string; risultato: { id: string; titolo: string; autore: string; licenza: Licenza; urlLicenza: string; fonte: string; tag: string[] }; byte: Uint8Array; estensione: string; tecnica: Tecnica; categoria?: unknown; tag?: unknown }

/** I 5 passi per un audio (effetto o brano) già richiesto alla fonte: lo stesso suono non entra due volte. */
export async function accogliAudio(dati: string, tipoNome: 'effetto' | 'brano', v: VoceAudio): Promise<{ asset: Asset; passi: RigaPasso[] }> {
  const tipo = TIPI_AUDIO[tipoNome], r = v.risultato
  const lib = a.librerie(dati)
  const gia = [...a.elenco(lib, { libreria: tipo.libreria }), ...a.elenco(lib, { libreria: tipo.libreria, stato: 'bocciato' })].find((x) => x.fonte === v.fonte)
  if (gia) throw new Errore(`Questo suono è già nella libreria (${gia.codice}${gia.revisione.stato === 'bocciato' ? ', bocciato' : ''})`)
  const estensione = v.estensione.toLowerCase().replace('.oga', '.ogg')
  if (!ESTENSIONI.includes(estensione)) throw new Errore(`Non è un file audio che conosciamo: ${estensione}`)
  const f = passoFonte(r, v.servizio, tipo)
  // prima la filiera automatica, sempre; poi, se c'è, la revisione di Nico sopra il suo esito
  const t = passoTag(f.trovati, laCategoria(v.categoria, f.trovati, tipo), v.tecnica, tipo)
  const r_ = rivedi(t.ordinati, v.tag, tipo)
  if (r_) { t.tag = r_.tag; t.riga = { passo: 'tag', esito: 'ok', righe: [...t.riga.righe, ...r_.righe] } }
  const categoria = r_ ? laCategoria(v.categoria, new Map(r_.tag.map((k) => [k, 100])), tipo) : laCategoria(v.categoria, f.trovati, tipo)
  const dati_ = {
    libreria: tipo.libreria, estensione: estensione.slice(1), origine: 'esterno', fonte: v.fonte, tag: t.tag,
    credito: { autore: r.autore || 'anonimo', titolo: r.titolo, fonte: r.fonte, licenza: r.licenza, urlLicenza: r.urlLicenza, servizio: v.servizio, id: r.id },
  }
  // nome NG: categoria e titolo ripulito; se c'è già, l'autore, poi un numero
  const base = `${categoria}/${r.titolo.replace(/\.(wav|mp3|ogg|flac|aiff?)$/i, '') || 'senza titolo'}`
  let x: Asset | null = null
  for (const nome of [base, `${base} ${r.autore}`, ...[2, 3, 4, 5].map((n) => `${base} ${n}`)]) {
    try { x = a.registra(lib, { ...dati_, nome }); break } catch (e) { if (!String((e as Error).message).startsWith('C\'è già')) throw e }
  }
  if (!x) throw new Errore(`Troppi asset con il nome «${r.titolo}»`)
  const dove = join(dati, 'librerie', x.cartella, `${x.nome}.${x.estensione}`)
  mkdirSync(dirname(dove), { recursive: true })
  writeFileSync(dove, v.byte)
  let analisi: RigaPasso
  try {
    const m = await analizzaAudio(dove, { ciclo: v.tecnica.loopable === true || t.tag.includes('ciclo') })
    analisi = { passo: 'analisi', esito: m.esito, righe: m.righe.map((y) => `${SEGNO[y.esito]} ${y.testo}`) }
  } catch (e) { analisi = analisiDellaFonte(v.tecnica, (e as Error).message) }
  const passi: RigaPasso[] = [f.riga, analisi, t.riga,
    { passo: 'nome', esito: 'ok', righe: [`${x.cartella}/${x.nome}.${x.estensione}`, `codice fisso ${x.codice}: non cambia se lo rinomini o lo sposti`] }]
  const dubbi = passi.filter((p) => p.esito !== 'ok').length
  passi.push({ passo: 'revisione', esito: dubbi ? 'dubbio' : 'ok', righe: [`entra in revisione, usabile subito${dubbi ? `: ${dubbi} passi da guardare` : ''}`] })
  writeFileSync(join(dirname(dove), `${x.nome}.filiera.json`), JSON.stringify(passi, null, 1))
  return { asset: x, passi }
}

/** Fa entrare un effetto sonoro trovato con la ricerca, passo per passo. */
export async function archiviaEffetto(l: LuogoCentralino, d: Record<string, unknown>): Promise<{ asset: Asset; passi: RigaPasso[] }> {
  const codice = d.connessione
  if (!connessioni(l).find((x) => x.codice === codice)?.spine.includes('suoni')) throw new Errore('Questa connessione non serve i suoni')
  const { servizio, risultato: r, file, tecnica } = await dettagli(l, codice, String(d.id ?? ''), 'suoni')
  const fonte = `${servizio.id}:${r.id}`
  const gia = a.elenco(a.librerie(l.dati), { libreria: LIBRERIA }).find((x) => x.fonte === fonte)
  if (gia) throw new Errore(`Questo suono è già nella libreria (${gia.codice})`)
  const estensione = extname(file.replace(/[?#].*$/, '')).toLowerCase() || `.${String(tecnica.type ?? '')}`
  if (!ESTENSIONI.includes(estensione.replace('.oga', '.ogg'))) throw new Errore(`Non è un file audio che conosciamo: ${file}`)
  return accogliAudio(l.dati, 'effetto', { fonte, servizio: servizio.nome, risultato: r, byte: await scarica(l, file), estensione, tecnica, categoria: d.categoria })
}

/** I passi della filiera di un asset, come sono stati scritti quando è entrato (vuoto se non ne ha). */
export function filiera(dati: string, x: Asset): RigaPasso[] {
  const f = fileAsset(dati, x)
  if (!f) return []
  const p = join(dirname(f), `${x.nome}.filiera.json`)
  return existsSync(p) ? JSON.parse(readFileSync(p, 'utf8')) as RigaPasso[] : []
}
