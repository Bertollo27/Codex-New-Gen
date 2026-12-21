// UN SET DA MOSTRARE A NICO in un colpo solo (comando «set.apri» della porta): tavolo nuovo col nome della scheda,
// il cartellino (cosa guardare e la domanda) e gli elementi, ognuno con la sua animazione e la sua nota.
// Se un file manca, il set non si crea a metà: si controlla tutto prima di scrivere.
import { existsSync } from 'node:fs'
import { type Contesto } from './archivio.ts'
import { ErroreComune } from './errori.ts'
import * as T from './tavolo.ts'

export function apri (ctx: Contesto, d: Record<string, unknown>): T.Tavolo {
  const ee = d.elementi
  if (!Array.isArray(ee) || !ee.length || ee.length > 40) throw new ErroreComune('Il set vuole da 1 a 40 elementi', 'MV-0006')
  const pronti = ee.map((x, i) => {
    const e = (typeof x === 'string' ? { file: x } : x) as Record<string, unknown>
    if (!e || typeof e !== 'object' || typeof e.file !== 'string') throw new ErroreComune(`Elemento ${i + 1} del set senza file`, 'MV-0006')
    if (!T.tipoDi(e.file) || !existsSync(e.file)) throw new ErroreComune(`Elemento ${i + 1} del set: file che il banco non apre o che non c'è (${e.file})`, 'MV-0003')
    return e
  })
  const t = T.nuovo(ctx, d.nome, { guarda: d.guarda, domanda: d.domanda })
  for (const e of pronti) T.metti(ctx, t.codice, e.file, { nome: e.nome, clip: e.clip, nota: e.nota })
  if (typeof d.velocita === 'number') T.velocita(ctx, t.codice, d.velocita)
  return T.leggi(ctx, t.codice)
}
