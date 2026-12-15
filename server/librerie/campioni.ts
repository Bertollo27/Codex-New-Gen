// LA FILIERA DEI CAMPIONI DEGLI STRUMENTI (Nico 15/12/2026: «i suoni scaricati dovrebbero passare tutti dalla filiera»).
// Ogni nota di uno strumento dell'orchestra passa dagli stessi cinque passi di ogni asset (RV8), con l'analisi adatta a
// un campione e non a un effetto:
//   1 FONTE: pacchetto, licenza e file dell'SFZ da cui viene la nota;
//   2 ANALISI: l'analizzatore audio (silenzi, clipping, picco) + INTONAZIONE rispetto alla nota dichiarata + VOLUME
//     FRA LE NOTE dello stesso strumento (una nota non si porta a -18 LUFS: piano e forte devono restare diversi);
//   3 TAG: dalla lista chiusa (famiglia, articolazione, dinamica);
//   4 NOME E CODICE: «campioni/<strumento>/<nota>» e codice fisso ca- nell'anagrafe comune;
//   5 REVISIONE: entra in revisione; una nota già bocciata resta bocciata.
// Il file si collega (o si copia) in dati/librerie/campioni/…; i passi accanto in <nome>.filiera.json.

import { copyFileSync, existsSync, linkSync, mkdirSync, writeFileSync } from 'node:fs'
import { dirname, extname, join } from 'node:path'
import { lancia } from '../centralino/ffmpeg.ts'
import { analizzaAudio } from './analisi-audio.ts'
import * as a from './anagrafe.ts'
import type { AnalisiAudio, Asset, Credito, EsitoPasso, FamigliaStrumento, RigaPasso } from '../../condiviso/tipi.ts'

const LIBRERIA = 'campioni'
const NOTE = ['do', 'do#', 're', 're#', 'mi', 'fa', 'fa#', 'sol', 'sol#', 'la', 'la#', 'si']
export const nomeNota = (n: number) => `${NOTE[((n % 12) + 12) % 12]}${Math.floor(n / 12) - 1}`
const SEGNO: Record<EsitoPasso, string> = { ok: '✓', dubbio: '?', no: '✗' }
const peggiore = (e: EsitoPasso[]): EsitoPasso => e.includes('no') ? 'no' : e.includes('dubbio') ? 'dubbio' : 'ok'

/** Le soglie dei campioni: centesimi di semitono e decibel. */
export const SOGLIE_CAMPIONI = { centOk: 25, centNo: 50, volumeDubbio: 6, volumeNo: 12, attacco: 0.08 }
/** La LISTA CHIUSA dei tag dei campioni. */
export const LISTA_TAG = ['archi', 'legni', 'ottoni', 'percussioni', 'pizzico', 'tastiere', 'tenuto', 'pizzicato', 'staccato', 'tremolo', 'vibrato', 'piano', 'mezzo forte', 'forte'] as const
const ARTICOLAZIONI: [RegExp, string][] = [[/pizz/, 'pizzicato'], [/stac|spic|short/, 'staccato'], [/trem/, 'tremolo'], [/vib/, 'vibrato'], [/sus|sustain|long|arco|legato|ord/, 'tenuto']]

// ---------- intonazione ----------
/** La frequenza fondamentale di un pezzo del suono (YIN semplificato): Hz, o null se non c'è una nota chiara. */
export function fondamentale(x: Float32Array, sr: number): number | null {
  const min = Math.floor(sr / 4200), max = Math.min(Math.floor(sr / 25), Math.floor(x.length / 2))
  if (max <= min + 2) return null
  const n = x.length - max, d = new Float32Array(max + 1)
  for (let t = 1; t <= max; t++) { let s = 0; for (let i = 0; i < n; i++) { const v = x[i] - x[i + t]; s += v * v } d[t] = s }
  // differenza normalizzata cumulativa: il primo minimo sotto la soglia è il periodo
  let somma = 0, tau = -1
  const c = new Float32Array(max + 1); c[0] = 1
  for (let t = 1; t <= max; t++) { somma += d[t]; c[t] = somma ? d[t] * t / somma : 1 }
  for (let t = min; t <= max; t++) if (c[t] < 0.15) { while (t + 1 <= max && c[t + 1] < c[t]) t++; tau = t; break }
  if (tau < 0) return null
  const [p, q, r] = [c[tau - 1] ?? c[tau], c[tau], c[tau + 1] ?? c[tau]]
  const fine = tau + (p - r) / (2 * (p - 2 * q + r) || 1)
  return sr / fine
}
async function intonazione(file: string, nota: number, dopo: number): Promise<[EsitoPasso, string]> {
  const sr = 22050
  const { uscita } = await lancia('ffmpeg', ['-hide_banner', '-nostdin', '-v', 'error', '-ss', String(Math.max(0, dopo) + 0.08), '-t', '0.35', '-i', file, '-ac', '1', '-ar', String(sr), '-f', 'f32le', '-'])
  const x = new Float32Array(uscita.buffer, uscita.byteOffset, Math.floor(uscita.byteLength / 4))
  const hz = fondamentale(x, sr)
  if (!hz) return ['dubbio', 'intonazione: nessuna nota chiara da misurare']
  const atteso = 440 * 2 ** ((nota - 69) / 12)
  const cent = Math.round(1200 * Math.log2(hz / atteso))
  const ottave = Math.round(cent / 1200), resto = cent - ottave * 1200
  if (ottave !== 0 && Math.abs(resto) <= SOGLIE_CAMPIONI.centNo) return ['dubbio', `intonazione: suona ${nomeNota(nota + 12 * ottave)} invece di ${nomeNota(nota)} (un'ottava ${ottave > 0 ? 'sopra' : 'sotto'}?)`]
  if (ottave !== 0 || Math.abs(resto) > SOGLIE_CAMPIONI.centNo) return ['no', `stonata: ${Math.round(hz)} Hz, ${cent > 0 ? '+' : ''}${cent} centesimi da ${nomeNota(nota)}`]
  return Math.abs(resto) > SOGLIE_CAMPIONI.centOk ? ['dubbio', `intonazione ${resto > 0 ? '+' : ''}${resto} centesimi: un po' ${resto > 0 ? 'crescente' : 'calante'}`] : ['ok', `intonata (${resto > 0 ? '+' : ''}${resto} centesimi)`]
}

// ---------- la filiera di uno strumento ----------
export interface NotaDaAccogliere { file: string; nota: number; credito: Credito; bocciata: boolean; pacchetto: string; sfz: string }
export interface Accolta { nota: number; asset: Asset; passi: RigaPasso[] }

/** Fa passare dalla filiera le note di uno strumento (insieme, per confrontare il volume fra le note). Le note già nell'anagrafe si saltano. */
export async function accogliStrumento(dati: string, strumento: { nome: string; famiglia: FamigliaStrumento }, note: NotaDaAccogliere[]): Promise<Accolta[]> {
  const lib = a.librerie(dati)
  const gia = new Set([...a.elenco(lib, { libreria: LIBRERIA }), ...a.elenco(lib, { libreria: LIBRERIA, stato: 'bocciato' })].map((x) => x.fonte))
  const percussione = strumento.famiglia === 'percussioni'
  const misure: { n: NotaDaAccogliere; m: AnalisiAudio | null; errore: string; tono: [EsitoPasso, string] | null }[] = []
  for (const n of note) {
    if (gia.has(`librerie:${n.credito.id}`) || !existsSync(n.file)) continue
    try {
      const m = await analizzaAudio(n.file)
      // le campane, i timpani e le altre percussioni intonate si misurano; i tamburi no
      const tono = percussione && !/campan|timpan|glock/i.test(strumento.nome) ? null : await intonazione(n.file, n.nota, m.silenzioInizio)
      misure.push({ n, m, errore: '', tono })
    } catch (e) { misure.push({ n, m: null, errore: (e as Error).message, tono: null }) }
  }
  // il volume di riferimento: la mediana delle note dello strumento
  const volumi = misure.map((x) => x.m?.lufs).filter((v): v is number => typeof v === 'number' && v > -70).sort((p, q) => p - q)
  const mediana = volumi.length ? volumi[Math.floor(volumi.length / 2)] : null
  const fuori: Accolta[] = []
  for (const { n, m, errore, tono } of misure) {
    const fonte: RigaPasso = { passo: 'fonte', esito: 'ok', righe: [`${n.pacchetto}: «${n.sfz}», licenza ${n.credito.licenza} di ${n.credito.autore}`, `file ${n.credito.id} → ${strumento.nome}, nota ${nomeNota(n.nota)}`] }
    const r: [EsitoPasso, string][] = []
    if (!m) r.push(['dubbio', `l'analizzatore non ha potuto misurare il file (${errore})`])
    else {
      // dall'analizzatore si tengono i controlli che valgono per un campione; il volume si giudica fra le note
      for (const x of m.righe) if (!/LUFS/.test(x.testo)) r.push([x.esito, x.testo])
      if (m.silenzioInizio > SOGLIE_CAMPIONI.attacco && m.silenzioInizio <= 0.3) r.push(['dubbio', `attacco in ritardo: ${m.silenzioInizio} s di silenzio prima della nota`])
      if (m.lufs !== null && m.lufs > -70 && mediana !== null) {
        const scarto = Math.round((m.lufs - mediana) * 10) / 10
        r.push(Math.abs(scarto) > SOGLIE_CAMPIONI.volumeNo ? ['no', `volume ${m.lufs} LUFS: ${scarto > 0 ? '+' : ''}${scarto} dB rispetto alle altre note`]
          : Math.abs(scarto) > SOGLIE_CAMPIONI.volumeDubbio ? ['dubbio', `volume ${m.lufs} LUFS: ${scarto > 0 ? '+' : ''}${scarto} dB rispetto alle altre note`] : ['ok', `volume ${m.lufs} LUFS, in linea con le altre note`])
      }
      if (tono) r.push(tono)
      else if (!percussione) r.push(['dubbio', 'intonazione non misurata'])
    }
    const analisi: RigaPasso = { passo: 'analisi', esito: peggiore(r.map((x) => x[0])), righe: r.map(([e, t]) => `${SEGNO[e]} ${t}`) }
    const p = `${n.sfz} ${n.credito.id}`.toLowerCase()
    const articolazione = percussione ? null : ARTICOLAZIONI.find(([re]) => re.test(p))?.[1] ?? null
    const tag: [string, number][] = [[strumento.famiglia, 100], ['mezzo forte', 80]]
    if (articolazione) tag.push([articolazione, 85])
    else if (!percussione) tag.push(['tenuto', 60])
    const passoTag: RigaPasso = { passo: 'tag', esito: tag.some(([, s]) => s < 70) ? 'dubbio' : 'ok', righe: [tag.map(([t, s]) => `${t} ${s}%`).join(' · '), ...tag.filter(([, s]) => s < 70).map(([t]) => `${t}: poco sicuro (l'SFZ non lo dice)`)] }
    const estensione = extname(n.file).slice(1).toLowerCase()
    let x: Asset | null = null
    const base = `${strumento.nome}/${nomeNota(n.nota).replace('#', ' diesis')}`
    for (const nome of [base, ...[2, 3, 4].map((k) => `${base} ${k}`)]) {
      try { x = a.registra(lib, { libreria: LIBRERIA, nome, estensione, origine: 'esterno', fonte: `librerie:${n.credito.id}`, tag: tag.map(([t]) => t), credito: n.credito }); break }
      catch (e) { if (!String((e as Error).message).startsWith('C\'è già')) throw e }
    }
    if (!x) continue
    const dove = join(dati, 'librerie', x.cartella, `${x.nome}.${x.estensione}`)
    mkdirSync(dirname(dove), { recursive: true })
    if (!existsSync(dove)) { try { linkSync(n.file, dove) } catch { copyFileSync(n.file, dove) } } // collegato se lo stesso disco, sennò copiato
    if (n.bocciata) x = a.decidi(lib, { codice: x.codice, esito: 'bocciato' })
    const passi = [fonte, analisi, passoTag, { passo: 'nome', esito: 'ok', righe: [`${x.cartella}/${x.nome}.${x.estensione}`, `codice fisso ${x.codice}`] } satisfies RigaPasso]
    const dubbi = passi.filter((q) => q.esito !== 'ok').length
    passi.push({ passo: 'revisione', esito: n.bocciata ? 'no' : dubbi ? 'dubbio' : 'ok', righe: [n.bocciata ? 'era già bocciata: resta bocciata' : `in revisione${dubbi ? `: ${dubbi} passi da guardare` : ''}`] })
    writeFileSync(join(dirname(dove), `${x.nome}.filiera.json`), JSON.stringify(passi, null, 1))
    fuori.push({ nota: n.nota, asset: x, passi })
  }
  return fuori
}
