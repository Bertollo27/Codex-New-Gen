// L'ANALIZZATORE AUDIO (passo 2 della filiera, RV8; specs/011-analisi-audio): dato un file (mp3, ogg, wav, flac…) misura
// durata, volume integrato (LUFS, EBU R128), picco vero, silenzi ai bordi, campioni tagliati (clipping) e, per i suoni
// in ciclo, il salto fra la fine e l'inizio (il «click»). Dà i numeri e le righe con l'esito, pronte per la filiera.
// Legge il file con ffmpeg, dal centralino. È l'analizzatore del tipo «audio»: le superfici avranno il loro.

import { lancia } from '../centralino/ffmpeg.ts'
import { Errore } from '../azioni/catalogo.ts'
import type { AnalisiAudio, EsitoPasso, RigaAnalisi } from '../../condiviso/tipi.ts'

/** Le soglie degli esiti (decibel e secondi). */
export const SOGLIE = {
  lufsMin: -24, lufsMax: -12, lufsGiusto: -18,  // fuori da qui: «troppo piano» o «troppo forte», Correggi porta a -18
  piccoMax: -1,                                  // sopra -1 dBTP rischia di distorcere al tavolo
  silenzio: 0.3,                                 // silenzio ai bordi oltre 0,3 s: da tagliare
  durataMin: 0.05,
  saltoDubbio: -30, saltoNo: -12,                // salto al punto di ciclo, in dB rispetto al pieno
}
const SILENZIO_DB = -60

const numero = (testo: string, re: RegExp) => { const m = re.exec(testo); return m ? Number(m[1]) : null }
const dB = (x: number) => x > 0 ? Math.round(20 * Math.log10(x) * 10) / 10 : -Infinity
const tondo = (x: number) => Math.round(x * 100) / 100

/** I primi o gli ultimi millisecondi del file, in un canale solo, come numeri da -1 a 1. */
async function bordo(file: string, fine: boolean): Promise<Float32Array> {
  const prima = fine ? ['-sseof', '-0.01'] : []
  const { uscita } = await lancia('ffmpeg', ['-hide_banner', '-nostdin', '-v', 'error', ...prima, '-i', file, ...(fine ? [] : ['-t', '0.01']), '-ac', '1', '-f', 'f32le', '-'])
  return new Float32Array(uscita.buffer, uscita.byteOffset, Math.floor(uscita.byteLength / 4))
}

export async function analizzaAudio(file: string, opzioni: { ciclo?: boolean } = {}): Promise<AnalisiAudio> {
  const info = JSON.parse(String((await lancia('ffprobe', ['-v', 'error', '-select_streams', 'a:0', '-show_entries', 'format=duration:stream=sample_rate,channels', '-of', 'json', file])).uscita)) as
    { streams?: { sample_rate?: string; channels?: number }[]; format?: { duration?: string } }
  const flusso = info.streams?.[0]
  if (!flusso) throw new Errore('Il file non ha un suono')
  const durata = tondo(Number(info.format?.duration ?? 0)), campionamento = Number(flusso.sample_rate ?? 0), canali = Number(flusso.channels ?? 0)
  const { messaggi } = await lancia('ffmpeg', ['-hide_banner', '-nostdin', '-nostats', '-i', file, '-af',
    `ebur128=peak=true:framelog=quiet,astats=measure_perchannel=none,silencedetect=n=${SILENZIO_DB}dB:d=0.05`, '-f', 'null', '-'])
  const riepilogo = messaggi.slice(messaggi.lastIndexOf('Summary:'))
  const lufs = numero(riepilogo, /I:\s+(-?[\d.]+) LUFS/), picco = numero(riepilogo, /Peak:\s+(-?[\d.]+) dBFS/)
  const piccoCampioni = numero(messaggi, /Peak level dB: (-?[\d.]+|-inf)/) ?? -Infinity, quanti = numero(messaggi, /Peak count: ([\d.]+)/) ?? 0
  const piatto = numero(messaggi, /Flat factor: ([\d.]+)/) ?? 0
  const clipping = piccoCampioni >= -0.1 && (piatto > 0 || quanti >= 3) ? quanti : 0
  // silenzi ai bordi: una pausa che parte da 0, e una che arriva alla fine (o non finisce mai)
  const inizi = [...messaggi.matchAll(/silence_start: (-?[\d.]+)/g)].map((m) => Math.max(0, Number(m[1])))
  const fini = [...messaggi.matchAll(/silence_end: ([\d.]+)/g)].map((m) => Number(m[1]))
  const silenzioInizio = inizi.length && inizi[0] < 0.01 ? tondo(Math.min(fini[0] ?? durata, durata)) : 0
  const ultimo = inizi.at(-1)
  const silenzioFine = ultimo !== undefined && ultimo > 0.01 && (fini.length < inizi.length || (fini.at(-1) ?? 0) >= durata - 0.02) ? tondo(durata - ultimo) : 0
  let saltoCiclo: number | null = null
  if (opzioni.ciclo) {
    const [a, b] = await Promise.all([bordo(file, true), bordo(file, false)])
    if (a.length && b.length) saltoCiclo = dB(Math.abs(a[a.length - 1] - b[0]))
  }

  const righe: RigaAnalisi[] = []
  const metti = (esito: EsitoPasso, testo: string) => righe.push({ esito, testo })
  metti(durata >= SOGLIE.durataMin ? 'ok' : 'no', `${durata} s · ${campionamento} Hz · ${canali === 1 ? 'mono' : canali === 2 ? 'stereo' : `${canali} canali`}`)
  if (lufs === null || lufs <= -70) metti('no', 'nessun suono: è tutto silenzio')
  else if (lufs < SOGLIE.lufsMin) metti('dubbio', `troppo piano (${lufs} LUFS): Correggi lo porta a ${SOGLIE.lufsGiusto}`)
  else if (lufs > SOGLIE.lufsMax) metti('dubbio', `troppo forte (${lufs} LUFS): Correggi lo porta a ${SOGLIE.lufsGiusto}`)
  else metti('ok', `volume ${lufs} LUFS`)
  if (clipping) metti('no', `distorto: ${clipping} campioni tagliati al massimo`)
  else if (picco !== null && picco > SOGLIE.piccoMax) metti('dubbio', `picco alto (${picco} dBTP): al tavolo può distorcere`)
  else if (picco !== null) metti('ok', `picco ${picco} dBTP`)
  if (silenzioInizio > SOGLIE.silenzio) metti('dubbio', `${silenzioInizio} s di silenzio all'inizio: da tagliare`)
  if (silenzioFine > SOGLIE.silenzio) metti('dubbio', `${silenzioFine} s di silenzio alla fine: da tagliare`)
  if (saltoCiclo !== null) {
    if (saltoCiclo > SOGLIE.saltoNo) metti('no', `click nel ciclo: salto di ${saltoCiclo} dB fra fine e inizio`)
    else if (saltoCiclo > SOGLIE.saltoDubbio) metti('dubbio', `ciclo da ascoltare: salto di ${saltoCiclo} dB fra fine e inizio`)
    else metti('ok', 'il ciclo si chiude senza click')
  }
  const esito: EsitoPasso = righe.some((r) => r.esito === 'no') ? 'no' : righe.some((r) => r.esito === 'dubbio') ? 'dubbio' : 'ok'
  return { durata, campionamento, canali, lufs, picco, silenzioInizio, silenzioFine, clipping, saltoCiclo, esito, righe }
}
