// IMPORTA L'ARCHIVIO DEGLI SPARTITI SCARICATO (Nico 15/12/2026). Uso:
//   node strumenti/librerie/importa-spartiti.ts <cartella degli spartiti>
// Ogni raccolta è una sottocartella con pacchetto.json (nome, autore, licenza, fonte). I brani si leggono da:
// - brani.json, se c'è: [{ file, titolo, autore?, licenza?, fonte?, tag? }] (lo scrive chi scarica, es. da PDMX);
// - le schede .rdf di Mutopia (titolo, compositore, stile, licenza, file MIDI);
// - altrimenti ogni file MIDI o MusicXML, con la licenza della raccolta.
// La licenza si controlla BRANO PER BRANO (quella del brano vince su quella della raccolta): fuori tutto ciò che non è
// CC0, pubblico dominio o CC BY 3.0/4.0. Scrive indice-spartiti.json, che il centralino usa per «Spartiti scaricati».
// Non archivia niente: i brani entrano nella libreria uno alla volta, scelti dal master nella ricerca.

import { readdirSync, readFileSync, writeFileSync, existsSync, statSync } from 'node:fs'
import { join, relative, basename, extname, resolve, sep, dirname } from 'node:path'
import { FILE_INDICE_SPARTITI, FORMATI, leggiMidi, leggiMusicXml, leggiRdfMutopia, type VoceSpartito } from '../../server/centralino/spartiti.ts'
import { licenzaAmmessa } from '../../server/centralino/licenze.ts'

const [cartellaArg] = process.argv.slice(2)
if (!cartellaArg) { console.error('Uso: node strumenti/librerie/importa-spartiti.ts <cartella degli spartiti>'); process.exit(1) }
const CARTELLA = resolve(cartellaArg)

interface Raccolta { nome: string; autore?: string; licenza?: string; fonte: string }
interface Brano { file: string; titolo?: string; autore?: string; licenza?: string; fonte?: string; tag?: string[] }
const tutti = (d: string): string[] => readdirSync(d).flatMap((n) => { const p = join(d, n); return statSync(p).isDirectory() ? tutti(p) : [p] })
const rel = (f: string) => relative(CARTELLA, f).split(sep).join('/')

/** Le parole delle fonti (stile, titolo, tag) tradotte nei tag della libreria: epoca, genere, forma. */
const PAROLE: [RegExp, string[]][] = [
  [/\bmedi(a)?eval\b|medioev/i, ['medievale']], [/renaissance|rinasc/i, ['rinascimentale']], [/baroque|barocc/i, ['barocco']],
  [/\bfolk\b|traditional|tradizional|popolar/i, ['popolare']],
  [/estampie|istampitta|saltarell|pavan|galliard|gagliard|bran(s)?le|basse ?danse|allemand|courant|corrente|volta\b|gavott|bourr[ée]e|minuet|minuett|jig\b|giga\b|reel\b|hornpipe|dance|danza|danse|tanz|ronde\b|tourdion|morisc/i, ['danza']],
  [/\bsong\b|\bsongs\b|\blied\b|lieder|chanson|canzon|canto|ballad|ballata|carol\b|villancico|frottol|madrigal/i, ['canto']],
  [/hymn|inno\b|chant|psalm|salmo|mass\b|messa\b|motet|mottett|kyrie|gloria\b|sacred|sacro|cantiga/i, ['sacro']],
  [/\bmarch\b|marcia|marche\b/i, ['marcia']],
]
function tagDa(...testi: (string | undefined)[]): string[] {
  const t = testi.filter(Boolean).join(' ')
  return [...new Set(PAROLE.flatMap(([re, tag]) => (re.test(t) ? tag : [])))]
}
const titoloDalFile = (f: string) => basename(f, extname(f)).replace(/[_-]+/g, ' ').trim()
function datiFile(f: string): Pick<VoceSpartito, 'metro' | 'tonalita'> & { titolo: string | null; autore: string | null } {
  const ext = extname(f).toLowerCase()
  if (FORMATI[ext]?.formato === 'midi') return { ...leggiMidi(readFileSync(f)), titolo: null, autore: null }
  if (ext === '.mxl') return { metro: null, tonalita: null, titolo: null, autore: null } // compresso: si legge solo il nome
  return leggiMusicXml(readFileSync(f, 'utf8'))
}
const eSpartito = (f: string) => {
  const ext = extname(f).toLowerCase()
  if (!FORMATI[ext]) return false
  return ext !== '.xml' || /<score-(partwise|timewise)/.test(readFileSync(f, 'utf8').slice(0, 4000))
}

const indice: VoceSpartito[] = []
const fuori: Record<string, number> = {}
for (const nome of readdirSync(CARTELLA)) {
  const dir = join(CARTELLA, nome)
  if (!statSync(dir).isDirectory()) continue
  const meta = join(dir, 'pacchetto.json')
  if (!existsSync(meta)) { console.log(`- ${nome}: manca pacchetto.json, saltata`); continue }
  const r = JSON.parse(readFileSync(meta, 'utf8')) as Raccolta
  const file = tutti(dir)
  let brani: Brano[]
  if (existsSync(join(dir, 'brani.json'))) brani = JSON.parse(readFileSync(join(dir, 'brani.json'), 'utf8')) as Brano[]
  else if (file.some((f) => f.endsWith('.rdf'))) {
    brani = file.filter((f) => f.endsWith('.rdf')).flatMap((f) => {
      const m = leggiRdfMutopia(readFileSync(f, 'utf8'))
      return m.midi && /\.midi?$/i.test(m.midi) ? [{ file: rel(join(dirname(f), m.midi)).slice(nome.length + 1), titolo: m.titolo, autore: m.autore, licenza: m.licenza, fonte: m.fonte, tag: tagDa(m.stile) }] : []
    })
  } else brani = file.filter(eSpartito).map((f) => ({ file: rel(f).slice(nome.length + 1) }))
  let dentro = 0
  for (const b of brani) {
    const f = join(dir, b.file)
    const scritta = b.licenza ?? r.licenza ?? ''
    if (!licenzaAmmessa(scritta)) { fuori[scritta || '(senza licenza)'] = (fuori[scritta || '(senza licenza)'] ?? 0) + 1; continue }
    if (!existsSync(f) || !FORMATI[extname(f).toLowerCase()]) { fuori['file mancante'] = (fuori['file mancante'] ?? 0) + 1; continue }
    const x = datiFile(f), titolo = b.titolo || x.titolo || titoloDalFile(f)
    indice.push({
      id: rel(f), titolo, autore: b.autore || x.autore || r.autore || '', licenza: scritta, fonte: b.fonte || r.fonte, raccolta: r.nome,
      tag: [...new Set([...tagDa(titolo, ...(b.tag ?? [])), ...(b.tag ?? []).map((t) => t.toLowerCase())])],
      formato: FORMATI[extname(f).toLowerCase()].formato, metro: x.metro, tonalita: x.tonalita,
    })
    dentro++
  }
  console.log(`+ ${r.nome}: ${dentro} brani su ${brani.length}`)
}
writeFileSync(join(CARTELLA, FILE_INDICE_SPARTITI), JSON.stringify(indice))
console.log(`Indice: ${indice.length} brani in ${FILE_INDICE_SPARTITI}`)
for (const [k, n] of Object.entries(fuori)) console.log(`  fuori: ${n} per «${k}»`)
