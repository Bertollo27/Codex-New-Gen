// L'ANALIZZATORE AUDIO (specs/011): volume, picco, silenzi ai bordi, clipping e click del ciclo, su file fatti da ffmpeg.
import { test, after } from 'node:test'
import assert from 'node:assert/strict'
import { execFileSync } from 'node:child_process'
import { mkdtempSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { analizzaAudio } from '../server/librerie/analisi-audio.ts'

const cartella = mkdtempSync(join(tmpdir(), 'ng-audio-'))
after(() => rmSync(cartella, { recursive: true, force: true }))
/** Un file di prova fatto da ffmpeg con i filtri dati. */
const fai = (nome: string, sorgente: string, filtri = 'anull') => {
  const f = join(cartella, nome)
  execFileSync('ffmpeg', ['-hide_banner', '-v', 'error', '-y', '-f', 'lavfi', '-i', sorgente, '-af', filtri, '-ar', '44100', f])
  return f
}

test('un suono giusto: volume nella fascia, niente silenzi, niente distorsione', async () => {
  const a = await analizzaAudio(fai('giusto.wav', 'sine=f=440:d=2', 'volume=1.6'))
  assert.equal(a.durata, 2); assert.equal(a.campionamento, 44100); assert.equal(a.canali, 1)
  assert.ok(a.lufs! > -24 && a.lufs! < -12, `lufs ${a.lufs}`)
  assert.equal(a.clipping, 0); assert.equal(a.silenzioInizio, 0); assert.equal(a.silenzioFine, 0)
  assert.equal(a.esito, 'ok', JSON.stringify(a.righe))
})

test('troppo piano e silenzi ai bordi diventano dubbi', async () => {
  const a = await analizzaAudio(fai('piano.wav', 'sine=f=440:d=1', 'volume=0.05,adelay=600,apad=pad_dur=0.8'))
  assert.equal(a.esito, 'dubbio')
  assert.ok(a.righe.some((r) => /troppo piano/.test(r.testo)))
  assert.ok(Math.abs(a.silenzioInizio - 0.6) < 0.05, `inizio ${a.silenzioInizio}`)
  assert.ok(Math.abs(a.silenzioFine - 0.8) < 0.05, `fine ${a.silenzioFine}`)
})

test('un suono tagliato al massimo è distorto', async () => {
  const a = await analizzaAudio(fai('distorto.wav', 'sine=f=200:d=1', 'volume=30'))
  assert.ok(a.clipping > 0); assert.equal(a.esito, 'no')
})

test('il ciclo: chiuso bene senza click, tagliato a metà onda con click', async () => {
  const bene = await analizzaAudio(fai('ciclo-bene.wav', 'sine=f=441:d=1', 'volume=1.6'), { ciclo: true })
  assert.ok(bene.righe.some((r) => /senza click/.test(r.testo)), JSON.stringify(bene.righe))
  const male = await analizzaAudio(fai('ciclo-male.wav', 'sine=f=441:d=1.00057', 'volume=6'), { ciclo: true })
  assert.ok(male.saltoCiclo! > -12, `salto ${male.saltoCiclo}`); assert.equal(male.esito, 'no')
})

test('un file che non è un suono dà un errore chiaro', async () => {
  const f = join(cartella, 'finto.wav'); writeFileSync(f, 'non sono un suono')
  await assert.rejects(analizzaAudio(f), /ffprobe non ha letto il file|non ha un suono/)
})
