// IMPORTA LE LIBRERIE SCARICATE (Nico 15/12/2026: «scaricali e aggiungili direttamente tu configurando tutti gli
// strumenti che riesci a comporre»). Uso:
//   node strumenti/librerie/importa.ts <cartella delle librerie> <cartella dati di NG>
// 1. Legge ogni pacchetto della cartella (una sottocartella per pacchetto, con pacchetto.json: nome, autore, licenza,
//    fonte) e tutti i suoi file SFZ; scrive indice-suoni.json, che il centralino usa per la ricerca «Librerie scaricate».
//    Un pacchetto senza licenza ammessa resta fuori.
// 2. Compone gli strumenti dell'orchestra: per ogni strumento sceglie l'SFZ più adatto (suono tenuto, estensione più
//    ampia) e aggiunge una nota per ogni campione, a velocità media, con l'azione dell'editor del suono. Ogni nota entra
//    in revisione come qualunque asset nuovo. Si può rilanciare: le note già prese si saltano.

import { readdirSync, readFileSync, writeFileSync, existsSync, statSync, mkdirSync } from 'node:fs'
import { join, relative, basename, extname, resolve, sep } from 'node:path'
import { leggiSfz, FILE_INDICE, AUDIO, type Regione, type VoceIndice } from '../../server/centralino/librerie.ts'
import { licenzaAmmessa, URL_LICENZA } from '../../server/centralino/licenze.ts'
import { eseguiSimulata } from '../../client/src/simulazioni/catalogo.ts'
import '../../client/src/simulazioni/indice.ts'
import type { FamigliaStrumento, Suono } from '../../condiviso/tipi.ts'

const [cartellaArg, datiArg] = process.argv.slice(2)
if (!cartellaArg || !datiArg) { console.error('Uso: node strumenti/librerie/importa.ts <cartella librerie> <cartella dati>'); process.exit(1) }
const CARTELLA = resolve(cartellaArg), DATI = resolve(datiArg)

interface Pacchetto { nome: string; autore: string; licenza: string; fonte: string }
const NOTE = ['Do', 'Do#', 'Re', 'Re#', 'Mi', 'Fa', 'Fa#', 'Sol', 'Sol#', 'La', 'La#', 'Si']
const nomeNota = (n: number) => `${NOTE[((n % 12) + 12) % 12]}${Math.floor(n / 12) - 1}`
const tutti = (d: string): string[] => readdirSync(d).flatMap((n) => { const p = join(d, n); return statSync(p).isDirectory() ? tutti(p) : [p] })
const rel = (f: string) => relative(CARTELLA, f).split(sep).join('/')

// ---------- 1. indice ----------
interface Sfz { file: string; pacchetto: Pacchetto; regioni: Regione[] }
const sfz: Sfz[] = []
const indice: VoceIndice[] = []
for (const nome of readdirSync(CARTELLA)) {
  const dir = join(CARTELLA, nome)
  if (!statSync(dir).isDirectory()) continue
  const meta = join(dir, 'pacchetto.json')
  if (!existsSync(meta)) { console.log(`- ${nome}: manca pacchetto.json, saltato`); continue }
  const p = JSON.parse(readFileSync(meta, 'utf8')) as Pacchetto
  if (!licenzaAmmessa(p.licenza)) { console.log(`- ${nome}: licenza «${p.licenza}» non ammessa, saltato`); continue }
  const visti = new Set<string>()
  let note = 0
  for (const f of tutti(dir).filter((x) => extname(x).toLowerCase() === '.sfz')) {
    let regioni: Regione[]
    try { regioni = leggiSfz(f).filter((r) => existsSync(r.sample) && AUDIO[extname(r.sample).toLowerCase()] && r.sample.startsWith(CARTELLA + sep)) } catch { continue }
    if (!regioni.length) continue
    sfz.push({ file: f, pacchetto: p, regioni })
    const strumento = basename(f, extname(f))
    for (const r of regioni) {
      const id = rel(r.sample)
      if (visti.has(id)) continue
      visti.add(id); note++
      const tag = rel(f).toLowerCase().replace(/\.sfz$/, '').split(/[^a-z0-9]+/).filter((t) => t.length > 1)
      indice.push({ id, titolo: `${strumento}${r.nota !== null ? ' · ' + nomeNota(r.nota) : ''}${r.velA < 127 ? ` · vel ${r.velA}` : ''}`, autore: p.autore, licenza: p.licenza, fonte: p.fonte, tag, pacchetto: p.nome, strumento, nota: r.nota })
    }
  }
  console.log(`+ ${p.nome}: ${note} campioni (${p.licenza})`)
}
writeFileSync(join(CARTELLA, FILE_INDICE), JSON.stringify(indice))
console.log(`Indice: ${indice.length} campioni in ${FILE_INDICE}`)

// ---------- 2. strumenti ----------
// nome nell'orchestra, famiglia, parole di ricerca, cosa cercare nel percorso dell'SFZ, cosa evitare
const STRUMENTI: [string, FamigliaStrumento, string, RegExp, RegExp?][] = [
  ['Violino', 'archi', 'violin', /violin/, /viola|harmonic/], ['Viola', 'archi', 'viola', /\bviola/, /harmonic/], ['Violoncello', 'archi', 'cello', /cello/, /harmonic/],
  ['Contrabbasso', 'archi', 'double bass', /double ?bass|contrabass|meatbass|smolken|sneakybass|string.?bass/, /harmonic/],
  ['Flauto', 'legni', 'flute', /flute/, /alto flute|pan ?flute|bass flute/], ['Oboe', 'legni', 'oboe', /oboe/], ['Clarinetto', 'legni', 'clarinet', /clarinet/, /bass clar/],
  ['Fagotto', 'legni', 'bassoon', /bassoon/, /contra/], ['Corno', 'ottoni', 'french horn', /horn/, /english|cor ?anglais/], ['Tromba', 'ottoni', 'trumpet', /trumpet/],
  ['Trombone', 'ottoni', 'trombone', /trombone/], ['Timpani', 'percussioni', 'timpani', /timpan/], ['Tamburo', 'percussioni', 'snare drum', /snare/],
  ['Arpa', 'pizzico', 'harp', /harp(?!sichord)/, /folk|lever|celtic.?harp|tagel|jaw|harpsichord/], ['Clavicembalo', 'tastiere', 'harpsichord', /harpsichord/], ['Organo', 'tastiere', 'pipe organ', /organ/, /electric|hammond/],
  ['Flauto dolce', 'legni', 'recorder', /recorder/], ['Cornamusa', 'legni', 'bagpipe', /bagpipe|squidpipe/], ['Arpa celtica', 'pizzico', 'folk harp', /folk.?harp|lever.?harp|celtic.?harp/],
  ['Salterio', 'pizzico', 'psaltery', /psaltery/], ['Ocarina', 'legni', 'ocarina', /ocarina/], ['Tagelharpa', 'archi', 'tagelharpa', /tagelharpa|horse.?pulse/],
  ['Tamburello', 'percussioni', 'tambourine', /tambourine/], ['Darbuka', 'percussioni', 'darbuka', /darbuka|darabuka/], ['Tamburo a cornice', 'percussioni', 'frame drum', /frame.?drum/],
  ['Campane tubolari', 'percussioni', 'tubular bells', /tubular.?bell/, /glock/], ['Glockenspiel', 'percussioni', 'glockenspiel', /glockenspiel/, /tubular/],
]
const TENUTO = /sus|sustain|long|arco|ord|vib|legato|normal/
const STACCATO = /pizz|stac|spic|trem|harm|trill|mute|flutter|release|\brel\b|marc|short|fx|noise|bend|gliss|swell|cresc/
function punteggio(s: Sfz, evita: RegExp | undefined, vuolePizzico: boolean) {
  const p = rel(s.file).toLowerCase()
  if (evita?.test(p)) return -1e9
  const note = new Set(s.regioni.map((r) => r.nota)).size
  return note + (TENUTO.test(p) ? 20 : 0) - (!vuolePizzico && STACCATO.test(p) ? 40 : 0)
}
// per ogni nota il campione a velocità media (la regione che copre 90, o la più vicina), primo giro dei round robin
function notePerCampione(regioni: Regione[]): Map<number, Regione> {
  const per = new Map<number, Regione>()
  const distanza = (r: Regione) => (r.velDa <= 90 && r.velA >= 90 ? 0 : Math.min(Math.abs(r.velDa - 90), Math.abs(r.velA - 90))) + (r.seq - 1) * 200
  for (const r of regioni) {
    if (r.nota === null) continue
    const g = per.get(r.nota)
    if (!g || distanza(r) < distanza(g)) per.set(r.nota, r)
  }
  return per
}

mkdirSync(join(DATI, 'banco'), { recursive: true })
const fileBanco = (k: string) => join(DATI, 'banco', `${k}.json`)
const banco = { leggi: async (k: string) => existsSync(fileBanco(k)) ? JSON.parse(readFileSync(fileBanco(k), 'utf8')) : null, scrivi: async (k: string, v: unknown) => writeFileSync(fileBanco(k), JSON.stringify(v, null, 1)) }
let s = await eseguiSimulata(banco, 'suono.leggi', null) as Suono
for (const [nome, famiglia, parole, cerca, evita] of STRUMENTI) {
  const pizzico = famiglia === 'pizzico' || famiglia === 'percussioni'
  const scelto = sfz.filter((x) => cerca.test(rel(x.file).toLowerCase())).sort((a, b) => punteggio(b, evita, pizzico) - punteggio(a, evita, pizzico))[0]
  // i campioni presi prima da un pacchetto che la regola ora esclude (es. il clavicembalo nell'Arpa) si bocciano
  let bocciate = 0
  for (const p of s.strumenti.find((x) => x.nome === nome)?.pezzi.filter((x) => x.revisione.stato !== 'bocciato' && evita?.test(x.credito.id.toLowerCase())) ?? []) {
    s = await eseguiSimulata(banco, 'revisione.decidi', { codice: p.codice, esito: 'bocciato' }) as Suono; bocciate++
  }
  if (!scelto || punteggio(scelto, evita, pizzico) < 0) { console.log(`  ${nome}: nessun pacchetto${bocciate ? ` (${bocciate} note bocciate perché ora escluse)` : ''}`); continue }
  const note = notePerCampione(scelto.regioni)
  const chiavi = [...note.keys()].sort((a, b) => a - b)
  let st = s.strumenti.find((x) => x.nome === nome)
  if (!st) {
    s = await eseguiSimulata(banco, 'suono.strumento.crea', { nome, famiglia, parole: `${parole} note`, da: Math.min(...scelto.regioni.map((r) => r.da)), a: Math.max(...scelto.regioni.map((r) => r.a)) }) as Suono
    st = s.strumenti.find((x) => x.nome === nome)!
  }
  let messe = 0, saltate = 0
  const strumentoSfz = basename(scelto.file, extname(scelto.file))
  for (const n of chiavi) {
    const r = note.get(n)!, id = rel(r.sample)
    const licenza = licenzaAmmessa(scelto.pacchetto.licenza)!
    const risultato = { id, titolo: `${strumentoSfz} · ${nomeNota(n)}`, autore: scelto.pacchetto.autore, licenza, urlLicenza: URL_LICENZA[licenza], fonte: scelto.pacchetto.fonte, anteprima: `/api/libreria?f=${encodeURIComponent(id)}`, tag: [], credito: '', connessione: '', servizio: 'librerie' }
    try { s = await eseguiSimulata(banco, 'suono.strumento.aggiungi', { strumento: st.codice, risultato, nota: n }) as Suono; messe++ } catch { saltate++ }
  }
  const finale = s.strumenti.find((x) => x.codice === st!.codice)!
  console.log(`  ${nome}: ${messe} note da «${rel(scelto.file)}»${saltate ? ` (${saltate} saltate)` : ''}${bocciate ? `, ${bocciate} bocciate perché ora escluse` : ''} · copertura ${finale.copertura.filter((c) => c.stato !== 'buco').length}/${finale.copertura.length}`)
}

// le note nuove passano subito dalla filiera (stessi argomenti: cartella delle librerie e dati)
await import('./ripassa-campioni.ts')
