// RIPASSA DALLA FILIERA LE NOTE DEGLI STRUMENTI (Nico 15/12/2026: «nel caso ci andrebbero ripassati»). Uso:
//   node strumenti/librerie/ripassa-campioni.ts <cartella delle librerie> <cartella dati di NG> [--rifai]
// Ogni nota dell'orchestra che non è ancora nell'anagrafe passa dai 5 passi (server/librerie/campioni.ts): entra con
// codice ca-, i suoi passi, e la nota dell'editor si segna col codice e l'esito. Le note bocciate restano bocciate.
// Si può rilanciare: le note già passate si saltano; con --rifai si rimisurano tutte (quando cambiano le regole
// dell'analisi) e i passi si riscrivono, codici e voti restano. L'importatore lo lancia da solo alla fine.

import { readFileSync, writeFileSync, existsSync } from 'node:fs'
import { join, resolve } from 'node:path'
import { accogliStrumento } from '../../server/librerie/campioni.ts'
import { chiudiLibrerie } from '../../server/librerie/anagrafe.ts'
import type { EsitoPasso, Strumento } from '../../condiviso/tipi.ts'

const [cartellaArg, datiArg] = process.argv.slice(2).filter((x) => !x.startsWith('--'))
const RIFAI = process.argv.includes('--rifai')
if (!cartellaArg || !datiArg) { console.error('Uso: node strumenti/librerie/ripassa-campioni.ts <cartella librerie> <cartella dati>'); process.exit(1) }
const CARTELLA = resolve(cartellaArg), DATI = resolve(datiArg)
const fileBanco = join(DATI, 'banco', 'suono.json')
if (!existsSync(fileBanco)) { console.log('Nessuna nota da ripassare: l\'editor del suono è vuoto'); process.exit(0) }

const banco = JSON.parse(readFileSync(fileBanco, 'utf8')) as { strumenti: Omit<Strumento, 'copertura'>[] }
const conta: Record<EsitoPasso, number> = { ok: 0, dubbio: 0, no: 0 }
let mancano = 0
for (const st of banco.strumenti) {
  const da = st.pezzi.filter((p) => RIFAI || !p.asset)
  if (!da.length) continue
  const note = da.map((p) => ({
    file: join(CARTELLA, ...p.credito.id.split('/')), nota: p.nota, credito: p.credito, bocciata: p.revisione.stato === 'bocciato',
    pacchetto: p.credito.id.split('/')[0], sfz: p.credito.titolo.split(' · ')[0] || p.credito.id,
  }))
  mancano += note.filter((n) => !existsSync(n.file)).length
  const accolte = await accogliStrumento(DATI, st, note, RIFAI)
  for (const x of accolte) {
    const p = da.find((q) => `librerie:${q.credito.id}` === x.asset.fonte)!
    p.asset = x.asset.codice
    p.filiera = x.passi.find((q) => q.passo === 'analisi')!.esito
    if (p.revisione.stato !== 'bocciato') conta[p.filiera]++
  }
  const dubbi = accolte.filter((x) => x.passi[1].esito !== 'ok' && x.asset.revisione.stato !== 'bocciato')
  console.log(`  ${st.nome}: ${accolte.filter((x) => x.asset.revisione.stato !== 'bocciato').length} note passate${dubbi.length ? `, da guardare: ${dubbi.map((x) => `${x.asset.nome} (${x.passi[1].righe.filter((r) => !r.startsWith('✓')).join('; ')})`).join(' · ')}` : ''}`)
  writeFileSync(fileBanco, JSON.stringify(banco, null, 1)) // dopo ogni strumento: si può fermare e riprendere
}
chiudiLibrerie()
console.log(`Filiera: ${conta.ok} ok, ${conta.dubbio} da guardare, ${conta.no} da scartare (analisi)${mancano ? ` · ${mancano} file non trovati` : ''}`)
