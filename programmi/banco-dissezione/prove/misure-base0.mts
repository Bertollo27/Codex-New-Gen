// Fa corpi/misure-base0.json: le misure (pezzi-misure/1) degli archetipi reali della base 0, con la stessa funzione del
// Banco. Ingresso: la cartella fatta da esporta.py del thread base 0 (corpi.json coi punti dello scheletro del Banco da
// alias_banco di punti-legati.json, e <nome>.bin coi vertici liv2 in float32).
// node --experimental-strip-types prove/misure-base0.mts <cartella>
import { readFileSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { misuraPunti, ossiDi, type Xyz } from '../src/misure/misure.ts'

const dir = process.argv[2]
const corpi = JSON.parse(readFileSync(join(dir, 'corpi.json'), 'utf8')) as { nome: string; punti: Record<string, Xyz> }[]
const out = corpi.filter((c) => c.nome.startsWith('reale_')).map((c) => {
  const V = new Float32Array(readFileSync(join(dir, c.nome + '.bin')).buffer.slice(0))
  return { nome: c.nome.replace(/^reale_/, ''), ossa: misuraPunti(V, ossiDi(c.punti)) }
})
writeFileSync('corpi/misure-base0.json', JSON.stringify({ formato: 'misure-base0/1', origine: 'base 0 liv2, archetipi reali (thread base 0, 21/12/2026; MakeHuman CC0)', corpi: out }))
console.log(out.map((c) => `${c.nome}: ${c.ossa.length} ossi`).join(' · '))
