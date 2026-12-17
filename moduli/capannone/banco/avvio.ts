// IL BANCO DA RIGA DI COMANDO (npm run banco -- --scala 500 --giorni 1). Gira su una campagna di prova in una
// cartella temporanea, mai sui dati veri; stampa il rapporto e scrive la riga di esito. Esce con 1 se una sonda
// fallisce o un obiettivo è rosso, così il giro notturno del Collaudo lo vede subito.

import { mkdtempSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { parseArgs } from 'node:util'
import { gira } from './giro.ts'
import { MOTORI } from './motori/indice.ts'
import { confronta, scriviEsito, testo } from './rapporto.ts'
import { SCALE } from './scenario.ts'
import { impronta } from './seme.ts'

const { values: a } = parseArgs({ options: {
  scala: { type: 'string', default: '500' }, giorni: { type: 'string' }, scatti: { type: 'string' },
  seme: { type: 'string', default: 'banco' }, motori: { type: 'string' }, tieni: { type: 'boolean', default: false },
  // Prove sul disco del pc2: ogni quante pagine il giornale scarica il WAL (di base 4000), o a ogni scrittura.
  wal: { type: 'string' }, 'checkpoint-ogni-scrittura': { type: 'boolean', default: false },
} })
const ricetta = SCALE[a.scala!]
if (!ricetta) throw new Error(`Scala sconosciuta: ${a.scala} (ci sono: ${Object.keys(SCALE).join(', ')})`)
const scatti = a.scatti ? Number(a.scatti) : Math.round(Number(a.giorni ?? 1) * 96)
if (!Number.isInteger(scatti) || scatti < 1) throw new Error('Gli scatti devono essere un intero da 1 in su')
const nomi = a.motori ? a.motori.split(',').map((x) => x.trim()).filter(Boolean) : Object.keys(MOTORI)
for (const n of nomi) if (!MOTORI[n]) throw new Error(`Motore non iscritto al banco: ${n} (ci sono: ${Object.keys(MOTORI).join(', ')})`)
const seme = /^\d+$/.test(a.seme!) ? Number(a.seme) : impronta(a.seme!)

const dati = mkdtempSync(join(tmpdir(), 'ng-banco-'))
try {
  const r = gira({ dati, campagna: 'banco', ricetta, seme, scatti, motori: nomi.map((n) => MOTORI[n]()),
    giornale: { walPagine: a.wal ? Number(a.wal) : undefined, checkpointOgniScrittura: a['checkpoint-ogni-scrittura'] } })
  const c = confronta(r)
  console.log(testo(r, c))
  console.log(`Esito scritto in ${scriviEsito(r, c)}`)
  if (r.problemi.length || c.some((x) => !x.verde)) process.exitCode = 1
} finally {
  if (a.tieni) console.log(`Campagna di prova tenuta in ${dati}`)
  else {
    // Su Windows il file della campagna resta aperto fino alla fine del processo: se non si cancella si avvisa e basta.
    try { rmSync(dati, { recursive: true, force: true }) } catch { console.log(`Cartella di prova non cancellata (file ancora aperti): ${dati}`) }
  }
}
