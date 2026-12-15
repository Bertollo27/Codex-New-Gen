// SCARICARE E ARCHIVIARE UNO SPARTITO come asset (Nico 15/12/2026). Il brano scelto nella ricerca (online, come
// Wikimedia Commons, o nell'archivio scaricato) si chiede di nuovo al suo servizio: il server non si fida di quello che
// dice la pagina e ricontrolla la licenza. Il file si scarica (o si copia) nella libreria «spartiti»
// (dati/librerie/<cartella>/<nome>.<estensione>, cartella dal genere) e si registra nell'anagrafe comune: codice
// fisso, tag (fonte, metro, tonalità), credito, revisione coi voti. Lo stesso brano non entra due volte.

import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs'
import { dirname, extname, join, resolve, sep } from 'node:path'
import { Errore } from '../azioni/catalogo.ts'
import { connessioni, dettagli, type LuogoCentralino } from '../centralino/centralino.ts'
import { FORMATI, leggiMidi, leggiMusicXml, metroTag } from '../centralino/spartiti.ts'
import * as a from './anagrafe.ts'
import type { Asset } from '../../condiviso/tipi.ts'

const MASSIMO = 5_000_000
/** La cartella del genere, dal primo tag che lo dice. */
const GENERI: [string, string][] = [['danza', 'danze'], ['canto', 'canti'], ['sacro', 'musica-sacra'], ['marcia', 'marce']]
const genere = (tag: string[]) => GENERI.find(([t]) => tag.includes(t))?.[1] ?? 'altri'

/** Il file vero di un asset nella cartella delle librerie, solo se c'è e sta lì dentro. */
export function fileAsset(dati: string, x: Asset): string | null {
  const radice = resolve(dati, 'librerie'), f = resolve(radice, x.cartella, `${x.nome}.${x.estensione}`)
  return f.startsWith(radice + sep) && existsSync(f) ? f : null
}

async function scarica(l: LuogoCentralino, file: string): Promise<Uint8Array> {
  if (!/^https?:\/\//.test(file)) return readFileSync(file)
  let r: Response
  try { r = await (l.fetch ?? fetch)(file, { headers: { 'user-agent': 'CodexNewGen/0.0.1' } }) } catch { throw new Errore('Il file non si scarica: rete spenta?') }
  if (!r.ok) throw new Errore(`Il file non si scarica: risponde ${r.status}`)
  const b = new Uint8Array(await r.arrayBuffer())
  if (b.length > MASSIMO) throw new Errore('File troppo grande per uno spartito')
  return b
}

export async function archivia(l: LuogoCentralino, d: Record<string, unknown>): Promise<Asset> {
  const codice = d.connessione ?? connessioni(l).find((x) => x.servizio === 'archivio-spartiti' && x.accesa)?.codice
  if (!codice) throw new Errore('Nessuna fonte di spartiti collegata e accesa')
  if (!connessioni(l).find((x) => x.codice === codice)?.spine.includes('spartiti')) throw new Errore('Questa connessione non serve gli spartiti')
  const { servizio, risultato: r, file, direttore } = await dettagli(l, codice, String(d.id ?? ''))
  const estensione = extname(file.replace(/[?#].*$/, '')).toLowerCase()
  if (!FORMATI[estensione]) throw new Errore(`Non è uno spartito (MIDI o MusicXML): ${file}`)
  const lib = a.librerie(l.dati), fonte = `${servizio.id}:${r.id}`
  const gia = [...a.elenco(lib, { libreria: 'spartiti' }), ...a.elenco(lib, { libreria: 'spartiti', stato: 'bocciato' })].find((x) => x.fonte === fonte)
  if (gia) return gia
  const byte = await scarica(l, file)
  const letto = FORMATI[estensione].formato === 'midi' ? leggiMidi(byte) : estensione === '.mxl' ? { metro: null, tonalita: null } : leggiMusicXml(new TextDecoder().decode(byte))
  const dati = {
    libreria: 'spartiti', estensione: estensione.slice(1), origine: 'esterno', fonte,
    tag: [...r.tag, ...(letto.metro ? [metroTag(letto.metro)] : []), ...(letto.tonalita ? [letto.tonalita] : [])],
    credito: { autore: r.autore || 'anonimo', titolo: r.titolo, fonte: r.fonte, licenza: r.licenza, urlLicenza: r.urlLicenza, servizio: servizio.nome, id: r.id },
  }
  // lo stesso titolo nello stesso genere: si aggiunge l'autore, poi un numero
  const base = `${genere(r.tag)}/${r.titolo || 'senza titolo'}`
  let x: Asset | null = null
  for (const nome of [base, `${base} ${r.autore}`, ...[2, 3, 4, 5].map((n) => `${base} ${n}`)]) {
    try { x = a.registra(lib, { ...dati, nome }); break } catch (e) { if (!String((e as Error).message).startsWith('C\'è già')) throw e }
  }
  if (!x) throw new Errore(`Troppi spartiti con il titolo «${r.titolo}»`)
  const dove = join(l.dati, 'librerie', x.cartella, `${x.nome}.${x.estensione}`)
  mkdirSync(dirname(dove), { recursive: true })
  writeFileSync(dove, byte)
  // i dati per il direttore (DO11) accanto al file: <nome>.direttore.json
  if (direttore !== undefined) writeFileSync(join(dirname(dove), `${x.nome}.direttore.json`), JSON.stringify(direttore, null, 1))
  return x
}
