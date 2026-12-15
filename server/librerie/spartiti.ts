// ARCHIVIARE UNO SPARTITO come asset (Nico 15/12/2026). Il brano scelto nella ricerca dell'archivio scaricato si
// copia nella libreria «spartiti» (dati/librerie/<cartella>/<nome>.<estensione>, cartella dal genere) e si registra
// nell'anagrafe comune: codice fisso, tag della fonte, credito, revisione coi voti. Lo stesso brano non entra due volte.

import { copyFileSync, existsSync, mkdirSync } from 'node:fs'
import { dirname, extname, join, resolve, sep } from 'node:path'
import { Errore } from '../azioni/catalogo.ts'
import { connessioni, type LuogoCentralino } from '../centralino/centralino.ts'
import { leggiIndice } from '../centralino/librerie.ts'
import { licenzaAmmessa, URL_LICENZA } from '../centralino/licenze.ts'
import { FILE_INDICE_SPARTITI, fileSpartito, type VoceSpartito } from '../centralino/spartiti.ts'
import * as a from './anagrafe.ts'
import type { Asset } from '../../condiviso/tipi.ts'

/** La cartella del genere, dal primo tag che lo dice. */
const GENERI: [string, string][] = [['danza', 'danze'], ['canto', 'canti'], ['sacro', 'musica-sacra'], ['marcia', 'marce']]
const genere = (tag: string[]) => GENERI.find(([t]) => tag.includes(t))?.[1] ?? 'altri'

/** Il file vero di un asset nella cartella delle librerie, solo se c'è e sta lì dentro. */
export function fileAsset(dati: string, x: Asset): string | null {
  const radice = resolve(dati, 'librerie'), f = resolve(radice, x.cartella, `${x.nome}.${x.estensione}`)
  return f.startsWith(radice + sep) && existsSync(f) ? f : null
}

export function archivia(l: LuogoCentralino, d: Record<string, unknown>): Asset {
  const c = connessioni(l).find((x) => x.servizio === 'archivio-spartiti' && x.accesa && x.indirizzo && (d.connessione === undefined || x.codice === d.connessione))
  if (!c) throw new Errore('Nessun archivio di spartiti collegato e acceso')
  const id = String(d.id ?? '')
  const v = leggiIndice<VoceSpartito>(c.indirizzo!, FILE_INDICE_SPARTITI).find((x) => x.id === id)
  const file = v && fileSpartito(c.indirizzo!, v.id)
  if (!v || !file) throw new Errore(`Brano non trovato nell'archivio: ${id}`)
  const licenza = licenzaAmmessa(v.licenza)
  if (!licenza) throw new Errore(`Licenza non ammessa: ${v.licenza}`)
  const lib = a.librerie(l.dati), fonte = `archivio-spartiti:${v.id}`
  const gia = [...a.elenco(lib, { libreria: 'spartiti' }), ...a.elenco(lib, { libreria: 'spartiti', stato: 'bocciato' })].find((x) => x.fonte === fonte)
  if (gia) return gia
  const extra = [v.raccolta, ...(v.metro ? [v.metro] : []), ...(v.tonalita ? [v.tonalita] : [])]
  const dati = {
    libreria: 'spartiti', estensione: extname(file).slice(1), tag: [...v.tag, ...extra], origine: 'esterno', fonte,
    credito: { autore: v.autore || 'anonimo', titolo: v.titolo, fonte: v.fonte, licenza, urlLicenza: URL_LICENZA[licenza], servizio: v.raccolta, id: v.id },
  }
  // lo stesso titolo nello stesso genere: si aggiunge l'autore, poi un numero
  const base = `${genere(v.tag)}/${v.titolo || 'senza titolo'}`
  let x: Asset | null = null
  for (const nome of [base, `${base} ${v.autore}`, ...[2, 3, 4, 5].map((n) => `${base} ${n}`)]) {
    try { x = a.registra(lib, { ...dati, nome }); break } catch (e) { if (!String((e as Error).message).startsWith('C\'è già')) throw e }
  }
  if (!x) throw new Errore(`Troppi spartiti con il titolo «${v.titolo}»`)
  const dove = join(l.dati, 'librerie', x.cartella, `${x.nome}.${x.estensione}`)
  mkdirSync(dirname(dove), { recursive: true })
  copyFileSync(file, dove)
  return x
}
