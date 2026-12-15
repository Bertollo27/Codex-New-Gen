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
export const SOGLIE_CAMPIONI = { centOk: 25, centNo: 50, volumeDubbio: 6, volumeNo: 12, attacco: 0.08, coda: 1.5 }
/** Strumenti dal suono non armonico (o che suonano in un'altra ottava): l'altezza non si misura. */
const SENZA_ALTEZZA = /timpan|campan|glock|tamb|darbuka|cornice/i
/** Colpi diversi (centro, bordo, schiocco), non note: il volume fra colpi vicini non si confronta. */
const COLPI = /tamb|darbuka|cornice/i
/** Strumenti che risuonano: la coda che si spegne non è silenzio da tagliare. */
const RISUONANO: FamigliaStrumento[] = ['pizzico', 'percussioni', 'tastiere']
const LARGHI = /cornamusa|bagpipe/i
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
async function intonazione(file: string, nota: number, dopo: number, largo = false): Promise<[EsitoPasso, string]> {
  // gli strumenti intonati a modo loro (la cornamusa) hanno una tolleranza più larga
  const ok = largo ? 40 : SOGLIE_CAMPIONI.centOk, no = largo ? 70 : SOGLIE_CAMPIONI.centNo
  const sr = 22050
  const { uscita } = await lancia('ffmpeg', ['-hide_banner', '-nostdin', '-v', 'error', '-ss', String(Math.max(0, dopo) + 0.08), '-t', '0.35', '-i', file, '-ac', '1', '-ar', String(sr), '-f', 'f32le', '-'])
  const x = new Float32Array(uscita.buffer, uscita.byteOffset, Math.floor(uscita.byteLength / 4))
  const hz = fondamentale(x, sr)
  if (!hz) return ['ok', 'intonazione non misurabile: il suono non ha una nota chiara (si giudica a orecchio)']
  const atteso = 440 * 2 ** ((nota - 69) / 12)
  const cent = Math.round(1200 * Math.log2(hz / atteso))
  const ottave = Math.round(cent / 1200), resto = cent - ottave * 1200
  // un'ottava sopra o sotto è quasi sempre la misura che prende un armonico (succede nelle note basse): conta il resto
  const ottava = ottave !== 0 ? ', misurata all\'ottava' : ''
  if (Math.abs(resto) > no) return ['no', `stonata: ${Math.round(hz)} Hz, ${cent > 0 ? '+' : ''}${cent} centesimi da ${nomeNota(nota)}`]
  return Math.abs(resto) > ok ? ['dubbio', `intonazione ${resto > 0 ? '+' : ''}${resto} centesimi: un po' ${resto > 0 ? 'crescente' : 'calante'}${ottava}`] : ['ok', `intonata (${resto > 0 ? '+' : ''}${resto} centesimi${ottava})`]
}

// ---------- la filiera di uno strumento ----------
export interface NotaDaAccogliere { file: string; nota: number; credito: Credito; bocciata: boolean; pacchetto: string; sfz: string }
export interface Accolta { nota: number; asset: Asset; passi: RigaPasso[] }
const cartellaDi = (nome: string) => `${LIBRERIA}/${nome.normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '')}`

/**
 * Fa passare dalla filiera le note di uno strumento (insieme, per confrontare il volume fra note vicine). Lo stesso file
 * può stare in due strumenti (due asset). Le note già passate si saltano; con rifai si rimisurano e i passi si riscrivono.
 * Le note bocciate entrano bocciate, senza analisi.
 */
export async function accogliStrumento(dati: string, strumento: { nome: string; famiglia: FamigliaStrumento }, note: NotaDaAccogliere[], rifai = false): Promise<Accolta[]> {
  const lib = a.librerie(dati), cartella = cartellaDi(strumento.nome)
  const presenti = new Map([...a.elenco(lib, { libreria: LIBRERIA }), ...a.elenco(lib, { libreria: LIBRERIA, stato: 'bocciato' })]
    .filter((x) => x.cartella === cartella).map((x) => [x.fonte, x]))
  const percussione = strumento.famiglia === 'percussioni'
  const altezza = !SENZA_ALTEZZA.test(strumento.nome)
  type Misura = { n: NotaDaAccogliere; gia: Asset | undefined; m: AnalisiAudio | null; errore: string; tono: [EsitoPasso, string] | null }
  const misure: Misura[] = []
  for (const n of note) {
    const gia = presenti.get(`librerie:${n.credito.id}`)
    if ((gia && !rifai) || !existsSync(n.file)) continue
    if (n.bocciata) { misure.push({ n, gia, m: null, errore: '', tono: null }); continue }
    try {
      const m = await analizzaAudio(n.file)
      misure.push({ n, gia, m, errore: '', tono: altezza ? await intonazione(n.file, n.nota, m.silenzioInizio, LARGHI.test(strumento.nome)) : null })
    } catch (e) { misure.push({ n, gia, m: null, errore: (e as Error).message, tono: null }) }
  }
  // il volume di riferimento di una nota: la mediana delle note vicine (due sotto e due sopra), perché le note gravi e
  // acute di uno strumento hanno per natura volumi diversi: si cerca la nota fuori posto, non la scala intera
  const misurate = misure.filter((x) => typeof x.m?.lufs === 'number' && x.m.lufs > -70).sort((p, q) => p.n.nota - q.n.nota)
  const riferimento = (x: Misura) => {
    const i = misurate.indexOf(x), vicine = [...misurate.slice(Math.max(0, i - 2), i), ...misurate.slice(i + 1, i + 3)].map((y) => y.m!.lufs!).sort((p, q) => p - q)
    return vicine.length >= 2 ? vicine[Math.floor(vicine.length / 2)] : null
  }
  const fuori: Accolta[] = []
  for (const x of misure) {
    const { n, m, errore, tono } = x
    const fonte: RigaPasso = { passo: 'fonte', esito: 'ok', righe: [`${n.pacchetto}: «${n.sfz}», licenza ${n.credito.licenza} di ${n.credito.autore}`, `file ${n.credito.id} → ${strumento.nome}, nota ${nomeNota(n.nota)}`] }
    const r: [EsitoPasso, string][] = []
    if (n.bocciata) r.push(['no', 'non analizzata: la nota era già bocciata'])
    else if (!m) r.push(['dubbio', `l'analizzatore non ha potuto misurare il file (${errore})`])
    else {
      // dall'analizzatore si tengono i controlli che valgono per un campione; volume e coda si giudicano qui
      for (const y of m.righe) if (!/LUFS|alla fine/.test(y.testo)) r.push([y.esito, y.testo])
      if (m.silenzioInizio > SOGLIE_CAMPIONI.attacco && m.silenzioInizio <= 0.3) r.push(['dubbio', `attacco in ritardo: ${m.silenzioInizio} s di silenzio prima della nota`])
      // la coda che si spegne è normale in un campione: è un dubbio solo se il silenzio dopo è lungo
      if (!RISUONANO.includes(strumento.famiglia) && m.silenzioFine > SOGLIE_CAMPIONI.coda) r.push(['dubbio', `${m.silenzioFine} s di silenzio alla fine: da tagliare`])
      const rif = riferimento(x)
      if (m.lufs !== null && m.lufs > -70 && rif !== null && !COLPI.test(strumento.nome)) {
        const scarto = Math.round((m.lufs - rif) * 10) / 10, testo = `volume ${m.lufs} LUFS: ${scarto > 0 ? '+' : ''}${scarto} dB rispetto alle note vicine`
        r.push(Math.abs(scarto) > SOGLIE_CAMPIONI.volumeNo ? ['no', testo] : Math.abs(scarto) > SOGLIE_CAMPIONI.volumeDubbio ? ['dubbio', testo] : ['ok', `volume ${m.lufs} LUFS, in linea con le note vicine`])
      }
      if (tono) r.push(tono)
      else if (!altezza) r.push(['ok', 'altezza non misurata: suono non armonico o in un\'altra ottava (si giudica a orecchio)'])
    }
    const analisi: RigaPasso = { passo: 'analisi', esito: peggiore(r.map((y) => y[0])), righe: r.map(([e, t]) => `${SEGNO[e]} ${t}`) }
    const p = `${n.sfz} ${n.credito.id}`.toLowerCase()
    const articolazione = percussione ? null : ARTICOLAZIONI.find(([re]) => re.test(p))?.[1] ?? null
    const tag: [string, number][] = [[strumento.famiglia, 100], ['mezzo forte', 80]]
    if (articolazione) tag.push([articolazione, 85])
    else if (!percussione) tag.push(['tenuto', 60])
    const passoTag: RigaPasso = { passo: 'tag', esito: tag.some(([, sic]) => sic < 70) ? 'dubbio' : 'ok', righe: [tag.map(([t, sic]) => `${t} ${sic}%`).join(' · '), ...tag.filter(([, sic]) => sic < 70).map(([t]) => `${t}: poco sicuro (l'SFZ non lo dice)`)] }
    let asset = x.gia ?? null
    if (!asset) {
      const base = `${cartella}/${nomeNota(n.nota).replace('#', ' diesis')}`
      for (const nome of [base, ...[2, 3, 4].map((k) => `${base} ${k}`)]) {
        try { asset = a.registra(lib, { libreria: LIBRERIA, nome, estensione: extname(n.file).slice(1).toLowerCase(), origine: 'esterno', fonte: `librerie:${n.credito.id}`, tag: tag.map(([t]) => t), credito: n.credito }); break }
        catch (e) { if (!String((e as Error).message).startsWith('C\'è già')) throw e }
      }
      if (!asset) continue
      if (n.bocciata) asset = a.decidi(lib, { codice: asset.codice, esito: 'bocciato' })
    }
    const dove = join(dati, 'librerie', asset.cartella, `${asset.nome}.${asset.estensione}`)
    mkdirSync(dirname(dove), { recursive: true })
    if (!existsSync(dove)) { try { linkSync(n.file, dove) } catch { copyFileSync(n.file, dove) } } // collegato se lo stesso disco, sennò copiato
    const passi = [fonte, analisi, passoTag, { passo: 'nome', esito: 'ok', righe: [`${asset.cartella}/${asset.nome}.${asset.estensione}`, `codice fisso ${asset.codice}`] } satisfies RigaPasso]
    const dubbi = passi.filter((q) => q.esito !== 'ok').length
    passi.push({ passo: 'revisione', esito: n.bocciata ? 'no' : dubbi ? 'dubbio' : 'ok', righe: [n.bocciata ? 'era già bocciata: resta bocciata' : `in revisione${dubbi ? `: ${dubbi} passi da guardare` : ''}`] })
    writeFileSync(join(dirname(dove), `${asset.nome}.filiera.json`), JSON.stringify(passi, null, 1))
    fuori.push({ nota: n.nota, asset, passi })
  }
  return fuori
}
