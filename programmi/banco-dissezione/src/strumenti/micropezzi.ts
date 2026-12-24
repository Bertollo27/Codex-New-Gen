// STUDIO DEI MICROPEZZI (Nico 24/12): per decidere la soglia sotto la quale un'isola di un pezzo passa al pezzo che la
// circonda. Su ogni modello studio (proposta + .glb) misura le isole e prova più soglie: quante isole e triangoli si
// spostano, quanti pezzi restano, e una foto prima/dopo (righe: senza, poi una per soglia; davanti e dietro).
// Solo lettura: scrive in <uscita>/micropezzi.json e <uscita>/<chiave>.png. Un modello alla volta; si ferma se la memoria
// del PC supera la quota (--memoria, di base 80%).
//   node src/strumenti/micropezzi.ts <cartella proposte> <cartella modelli> <uscita> [--soglie 0.0025,0.005,0.01] [--memoria 80]
import { mkdirSync, readdirSync, readFileSync, writeFileSync } from 'node:fs'
import { freemem, totalmem } from 'node:os'
import { basename, join } from 'node:path'
import { testoInByte } from '../colore/bitset.ts'
import { misure, unisciMicropezzi, viciniPerLato } from '../colore/micropezzi.ts'
import { NON_VISTO, propostaValida } from '../colore/proposta.ts'
import { salda } from '../colore/superficie.ts'
import { coloreDi, disegna, nuova, png } from './foto.ts'
import { trovaModello, tutti } from './taglio-tutti.ts'

const [proposte, modelli, uscita, ...resto] = process.argv.slice(2)
if (!proposte || !modelli || !uscita) { console.log('uso: node src/strumenti/micropezzi.ts <cartella proposte> <cartella modelli> <uscita> [--soglie 0.0025,0.005,0.01] [--memoria 80]'); process.exit(2) }
const opz = (n: string) => { const i = resto.indexOf(n); return i >= 0 ? resto[i + 1] : undefined }
const soglie = (opz('--soglie') ?? '0.0025,0.005,0.01').split(',').map(Number), quota = Number(opz('--memoria') ?? 80)
mkdirSync(uscita, { recursive: true })
const glb = tutti(modelli).filter((f) => /\.glb$/i.test(f)), esiti: unknown[] = []
const bins = [0.001, 0.0025, 0.005, 0.01, 0.02, 0.05, Infinity]
for (const fp of readdirSync(proposte).filter((f) => f.endsWith('.pezzi_proposta.json')).sort()) {
  const chiave = basename(fp).replace('.pezzi_proposta.json', '')
  const usata = 100 * (1 - freemem() / totalmem())
  if (usata > quota) { console.log(`fermo: memoria al ${usata.toFixed(0)}% (quota ${quota}%)`); break }
  try {
    const p = propostaValida(JSON.parse(readFileSync(join(proposte, fp), 'utf8')))
    const m = await trovaModello(glb, chiave, p.facce)
    if (!m) { esiti.push({ chiave, esito: 'modello non trovato coi triangoli giusti' }); console.log(`${chiave}: modello non trovato`); continue }
    const tri = m.tri, s = salda(tri), nt = s.nt, T = p.tipi.length
    const lab = testoInByte(p.lab, nt), zona = testoInByte(p.zona, nt), pezzo = new Int32Array(nt)
    for (let i = 0; i < nt; i++) pezzo[i] = lab[i] === NON_VISTO ? -1 : zona[i] * T + lab[i]
    const { area, altezza } = misure(tri), v = viciniPerLato(s)
    // le isole di partenza, per lato equivalente (frazione dell'altezza)
    const tot = area.reduce((a, b) => a + b, 0), isto = bins.map(() => ({ isole: 0, area: 0 }))
    const vista = new Uint8Array(nt)
    for (let t = 0; t < nt; t++) {
      if (vista[t] || pezzo[t] < 0) continue
      let a = 0; const pila = [t]; vista[t] = 1
      while (pila.length) { const u = pila.pop()!; a += area[u]; for (let i = v.ini[u]; i < v.ini[u + 1]; i++) { const w = v.vic[i]; if (!vista[w] && pezzo[w] === pezzo[u]) { vista[w] = 1; pila.push(w) } } }
      const b = bins.findIndex((x) => Math.sqrt(a) / altezza < x); isto[b].isole++; isto[b].area += a / tot * 100
    }
    const L = 420, A = 500, im = nuova(L * 2, A * (soglie.length + 1)), righe: unknown[] = []
    for (const [r, sg] of [0, ...soglie].entries()) {
      const e = sg ? unisciMicropezzi(pezzo, v, area, altezza, new Set(), { lato: sg }) : { pezzo, isoleUnite: 0, triangoliSpostati: 0, isoleRimaste: 0 }
      const col = (t: number) => e.pezzo[t] < 0 ? null : coloreDi(p.tipi[e.pezzo[t] % T])
      disegna(im, tri, col, 0, [0, r * A, L, A]); disegna(im, tri, col, 180, [L, r * A, L, A])
      const vivi = new Set(e.pezzo); vivi.delete(-1)
      righe.push({ soglia: sg, cm: +(sg * altezza * 100).toFixed(2), isoleUnite: e.isoleUnite, isoleRimaste: e.isoleRimaste, triangoliSpostati: e.triangoliSpostati, quota: +(e.triangoliSpostati / nt * 100).toFixed(2), pezzi: vivi.size })
    }
    writeFileSync(join(uscita, `${chiave}.png`), png(im))
    const x = { chiave, modello: m.nome, triangoli: nt, altezza: +altezza.toFixed(3), programma: p.programma, isole: isto.map((q, i) => ({ sotto: bins[i], isole: q.isole, area: +q.area.toFixed(2) })), righe }
    esiti.push(x); console.log(`${chiave}: ${JSON.stringify(righe)}`)
  } catch (e) { esiti.push({ chiave, esito: `errore: ${e instanceof Error ? e.message : String(e)}` }); console.log(`${chiave}: errore ${e instanceof Error ? e.message : e}`) }
  writeFileSync(join(uscita, 'micropezzi.json'), JSON.stringify({ soglie, esiti }, null, 1))
}
