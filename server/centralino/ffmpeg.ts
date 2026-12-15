// FFMPEG, il programma locale che legge i file audio (A34: i programmi locali si chiamano dal centralino). Serve
// all'analisi tecnica dei suoni (passo 2 della filiera, RV8). Se sul PC non c'è, lo dice chiaro.

import { execFile } from 'node:child_process'
import { Errore } from '../azioni/catalogo.ts'

const MASSIMO = 64 * 1024 * 1024

/** Esegue ffmpeg o ffprobe e dà l'uscita (stdout come byte, stderr come testo). */
export function lancia(programma: 'ffmpeg' | 'ffprobe', argomenti: string[], tempo = 60_000): Promise<{ uscita: Buffer; messaggi: string }> {
  return new Promise((ok, no) => {
    execFile(programma, argomenti, { timeout: tempo, windowsHide: true, encoding: 'buffer', maxBuffer: MASSIMO }, (e, out, err) => {
      if (e && (e as NodeJS.ErrnoException).code === 'ENOENT') return no(new Errore(`${programma} non è installato su questo PC: serve per analizzare i suoni`))
      if (e) return no(new Errore(`${programma} non ha letto il file: ${String(err).trim().split('\n').at(-1) ?? e.message}`))
      ok({ uscita: out, messaggi: String(err) })
    })
  })
}
