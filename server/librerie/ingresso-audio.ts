// INGRESSO AUDIO (Nico 15/12/2026): un solo canale per tutti gli audio da importare, brani ed effetti, anche quelli del
// Codex di prima. Prima una SCREMATURA GROSSA automatica (licenza, silenzio, distorsione, doppioni, durata), poi la lista
// d'ascolto: Nico ascolta e decide «Tieni come brano», «Tieni come effetto» o «Scarta». Chi resta passa dalla filiera
// (accogliAudio: libreria «brani» o «effetti-sonori»); chi è scartato va nel censimento col motivo.
// L'elenco da smistare sta in dati/ingresso-audio/indice.json: lo scrive strumenti/librerie/ingresso-audio.ts.

import { existsSync, readFileSync, renameSync, writeFileSync } from 'node:fs'
import { extname, join } from 'node:path'
import { Errore } from '../azioni/catalogo.ts'
import { licenzaAmmessa, URL_LICENZA } from '../centralino/licenze.ts'
import { accogliAudio, tagAutomatici, TIPI_AUDIO } from './effetti-sonori.ts'
import { connessioni, dettagli, type LuogoCentralino } from '../centralino/centralino.ts'
import * as a from './anagrafe.ts'
import type { AnalisiAudio, IngressoAudio, Licenza, VoceIngresso, VoceIngressoPagina } from '../../condiviso/tipi.ts'

export const FILE_INGRESSO = join('ingresso-audio', 'indice.json')
/** Una CC BY scritta senza versione (né SA, NC, ND): ammessa solo dopo averla ricontrollata alla fonte. */
export const senzaVersione = (l: string) => /^cc[ -]?by$|^attribution$/i.test(l.trim())
const MUSICA = /\b(music|musica|song|theme|tema|brano|track|loop music|soundtrack|ost|ballad|march|waltz)\b/i

/** Brano o effetto: la proposta che Nico può cambiare. */
export function proposta(v: { titolo: string; tag: string[]; categoria?: string | null }, durata: number | null): 'brano' | 'effetto' {
  if (v.categoria && /music|musica|brano/i.test(v.categoria)) return 'brano'
  // una categoria della fonte che non è musica dice già che è un effetto: la durata non conta (sottofondi lunghi)
  if (v.categoria) return 'effetto'
  if (MUSICA.test(`${v.titolo} ${v.tag.join(' ')}`)) return 'brano'
  return durata !== null && durata > 45 ? 'brano' : 'effetto'
}

/** La scrematura grossa: il motivo per cui un audio resta fuori senza nemmeno arrivare all'ascolto, o null. */
export function screma(v: { licenza: string; autore: string }, m: AnalisiAudio | null, errore: string, doppioneDi: string | null): string | null {
  if (!v.licenza.trim()) return 'senza licenza'
  // «CC BY» senza versione (il Codex di prima la scriveva così): si ricontrolla alla fonte quando Nico lo tiene
  if (!licenzaAmmessa(v.licenza) && !senzaVersione(v.licenza)) return `licenza non ammessa (${v.licenza})`
  // la CC BY vuole il credito: senza autore non si può dare (B12)
  if ((/BY/i.test(licenzaAmmessa(v.licenza) ?? '') || senzaVersione(v.licenza)) && !v.autore.trim()) return 'credito incompleto (manca l\'autore)'
  if (doppioneDi) return `doppione di «${doppioneDi}»`
  if (!m) return `il file non si legge (${errore})`
  if (m.lufs === null || m.lufs <= -70) return 'solo silenzio'
  if (m.clipping > 0) return `distorto (${m.clipping} campioni tagliati)`
  if (m.durata < 0.1) return 'troppo corto'
  return null
}

function leggiIndice(dati: string): VoceIngresso[] {
  const f = join(dati, FILE_INGRESSO)
  return existsSync(f) ? JSON.parse(readFileSync(f, 'utf8')) as VoceIngresso[] : []
}
function scriviIndice(dati: string, v: VoceIngresso[]) {
  const f = join(dati, FILE_INGRESSO)
  writeFileSync(f + '.tmp', JSON.stringify(v, null, 1)); renameSync(f + '.tmp', f)
}
// la categoria della fonte (es. «ambiente» del Codex di prima) conta come un suo tag
const conCategoria = (v: VoceIngresso) => ({ titolo: v.titolo, tag: v.categoria ? [...v.tag, v.categoria] : v.tag })
// alla pagina va tutto tranne il percorso del file, più i tag che la filiera automatica dà (con la sicurezza) per brano e per effetto
const pubblica = (v: VoceIngresso): VoceIngressoPagina => {
  const { file: _, ...resto } = v
  return { ...resto, tagProposti: { brano: tagAutomatici('brano', conCategoria(v)), effetto: tagAutomatici('effetto', conCategoria(v)) } }
}

/** Quello che vede la pagina: prima le voci da ascoltare, poi le decise; le scremate a parte, contate per motivo. */
export function leggi(dati: string): IngressoAudio {
  const tutte = leggiIndice(dati)
  const scremate = tutte.filter((v) => v.scrematura && !v.decisione)
  const perMotivo: Record<string, number> = {}
  for (const v of scremate) { const k = v.scrematura!.replace(/ \(.*$|«.*$/, '').trim(); perMotivo[k] = (perMotivo[k] ?? 0) + 1 }
  return {
    daAscoltare: tutte.filter((v) => !v.scrematura && !v.decisione).map(pubblica),
    decise: tutte.filter((v) => v.decisione).map(pubblica),
    scremate: scremate.map(pubblica), perMotivo,
    faccette: { brano: { ...TIPI_AUDIO.brano.faccette }, effetto: { ...TIPI_AUDIO.effetto.faccette } },
  }
}

/** La licenza ricontrollata alla fonte: per ora Freesound (il link della voce dice il numero del suono). */
async function allaFonte(l: LuogoCentralino, fonte: string): Promise<Licenza> {
  const n = /freesound\.org\/people\/[^/]+\/sounds\/(\d+)/.exec(fonte)?.[1]
  if (!n) throw new Errore('La licenza dice «CC BY» senza versione e la fonte non si può ricontrollare: scartalo o cercalo di nuovo')
  const c = connessioni(l).find((x) => x.servizio === 'freesound' && x.accesa)
  if (!c) throw new Errore('Per ricontrollare la licenza alla fonte accendi la connessione a Freesound')
  return (await dettagli(l, c.codice, n, 'suoni')).risultato.licenza
}

/** Il file di una voce, per l'ascolto (solo se è nell'elenco e c'è ancora). */
export function fileVoce(dati: string, id: string): string | null {
  const v = leggiIndice(dati).find((x) => x.id === id)
  return v && existsSync(v.file) ? v.file : null
}

/** La decisione di Nico: tieni come brano o come effetto (passa dalla filiera), scarta (va nel censimento), o rimetti in ascolto. */
export async function decidi(l: LuogoCentralino, d: Record<string, unknown>): Promise<IngressoAudio> {
  const dati = l.dati
  const tutte = leggiIndice(dati), v = tutte.find((x) => x.id === d.id)
  if (!v) throw new Errore('Audio sconosciuto nell\'ingresso')
  if (v.decisione && d.come !== 'rimetti') throw new Errore('Questo audio è già stato deciso')
  const quando = new Date().toISOString()
  if (d.come === 'rimetti') { v.decisione = null; v.scrematura = null }
  else if (d.come === 'scarta') {
    const motivo = String(d.motivo ?? '').trim().slice(0, 80) || 'non mi piace'
    a.escludi(a.librerie(dati), { libreria: TIPI_AUDIO[v.proposta].libreria, fonte: `ingresso:${v.servizio}:${v.idFonte}`, nome: v.titolo, motivo })
    v.decisione = { come: 'scarta', codice: null, motivo, quando }
  } else if (d.come === 'brano' || d.come === 'effetto') {
    let licenza = licenzaAmmessa(v.licenza)
    if (!licenza && senzaVersione(v.licenza)) licenza = await allaFonte(l, v.fonte)
    if (!licenza) throw new Errore(`Licenza non ammessa: ${v.licenza}`)
    if (!existsSync(v.file)) throw new Errore('Il file non c\'è più')
    const x = await accogliAudio(dati, d.come, {
      fonte: `ingresso:${v.servizio}:${v.idFonte}`, servizio: v.servizio, estensione: extname(v.file), byte: readFileSync(v.file), tecnica: v.durata === null ? {} : { duration: v.durata },
      risultato: { id: v.idFonte, titolo: v.titolo, autore: v.autore || 'anonimo', licenza, urlLicenza: URL_LICENZA[licenza], fonte: v.fonte || v.servizio, tag: conCategoria(v).tag }, categoria: d.categoria, tag: d.tag,
    })
    v.decisione = { come: d.come, codice: x.asset.codice, motivo: '', quando }
  } else throw new Errore('Scegli: brano, effetto, scarta o rimetti')
  scriviIndice(dati, tutte)
  return leggi(dati)
}
