// CONFRONTO FRA DUE SCANSIONI A PEZZI (Nico 22/12 03:33: «procedi con lo script per il taglio intelligente»: il taglio
// nel solco è spento, ora i pezzi li divide il riconoscitore). Mette in fila, per ogni modello, la scansione vecchia
// (sopra) e quella nuova (sotto), di fronte e di tre quarti, un colore per tipo, dal modello riuscito meglio al
// peggiore. Solo lettura: non tocca fascicoli né modelli. Le proposte vecchie si mostrano anche se il Banco le
// scartava (zona fuori scala): servono solo per la foto.
//
//   node src/strumenti/confronta-scansioni.ts <proposte vecchie> <proposte nuove> <cartella modelli> <uscita> [giro.json]
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs'
import { basename, join } from 'node:path'
import { testoInByte } from '../colore/bitset.ts'
import { NON_VISTO, pezziDaProposta, propostaValida, type PezziProposta } from '../colore/proposta.ts'
import { coloreDi, png } from './foto.ts'
import { fotoPrimaDopo, trovaModello, tutti } from './taglio-tutti.ts'

export interface Quote { tipiVeri: number; daClassificare: number; nonVisto: number }

/** Le quote sulle facce: con un tipo vero, «da classificare», mai viste. */
export function quote (p: Pick<PezziProposta, 'lab' | 'tipi' | 'facce'>): Quote {
  const lab = testoInByte(p.lab, p.facce), DC = p.tipi.indexOf('da_classificare')
  let v = 0, d = 0, n = 0
  for (const x of lab) { if (x === NON_VISTO) n++; else if (x === DC || x >= p.tipi.length) d++; else v++ }
  const t = p.facce || 1, r = (x: number) => +(x / t).toFixed(3)
  return { tipiVeri: r(v), daClassificare: r(d), nonVisto: r(n) }
}

interface Riga { chiave: string; nome: string; esito: string; prima?: Quote; dopo?: Quote; pezzi?: number; foto?: string; valida?: string; giro?: Record<string, unknown> }

const esc = (s: string) => s.replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]!)
const pc = (x?: number) => x === undefined ? '–' : `${Math.round(x * 100)}%`

function leggiProposta (f: string): PezziProposta | null {
  try { const p = JSON.parse(readFileSync(f, 'utf8')) as PezziProposta; testoInByte(p.lab, p.facce); return p } catch { return null }
}

export async function confronta (vecchie: string, nuove: string, modelli: string, uscita: string, giro?: string): Promise<Riga[]> {
  const glb = tutti(modelli).filter((f) => /\.glb$/i.test(f)), righe: Riga[] = []
  const g = giro && existsSync(giro) ? JSON.parse(readFileSync(giro, 'utf8')) : null
  const delGiro = (k: string) => (Array.isArray(g) ? g : g?.modelli ?? []).find((x: { chiave?: string }) => x.chiave === k)
  mkdirSync(uscita, { recursive: true })
  const vecchi = new Map(tutti(vecchie).filter((f) => f.endsWith('.pezzi_proposta.json')).map((f) => [basename(f).replace('.pezzi_proposta.json', ''), f]))
  for (const fp of tutti(nuove).filter((f) => f.endsWith('.pezzi_proposta.json'))) {
    const chiave = basename(fp).replace('.pezzi_proposta.json', '')
    try {
      const nuova = JSON.parse(readFileSync(fp, 'utf8')) as PezziProposta
      let valida = ''
      try { propostaValida(nuova) } catch (e) { valida = e instanceof Error ? e.message : String(e) }
      const fv = vecchi.get(chiave), vecchia = fv ? leggiProposta(fv) : null
      const m = await trovaModello(glb, chiave, nuova.facce)
      if (!m) { righe.push({ chiave, nome: chiave, esito: 'modello non trovato (o con un numero di triangoli diverso)', dopo: quote(nuova), valida, giro: delGiro(chiave) }); continue }
      const dopo = testoInByte(nuova.lab, nuova.facce)
      const prima = vecchia && vecchia.facce === nuova.facce ? testoInByte(vecchia.lab, vecchia.facce) : null
      const col = (b: Uint8Array | null, tipi: string[]) => (t: number): [number, number, number] | null => !b || b[t] === NON_VISTO ? null : b[t] >= tipi.length || tipi[b[t]] === 'da_classificare' ? [95, 95, 100] : coloreDi(tipi[b[t]])
      const foto = `${chiave}.png`
      writeFileSync(join(uscita, foto), png(fotoPrimaDopo(m.tri, col(prima, vecchia?.tipi ?? []), col(dopo, nuova.tipi))))
      let pezzi: number | undefined
      if (!valida) pezzi = pezziDaProposta(propostaValida(nuova)).length
      righe.push({ chiave, nome: m.nome, esito: 'confrontato', prima: prima ? quote(vecchia!) : undefined, dopo: quote(nuova), pezzi, foto, valida, giro: delGiro(chiave) })
      console.log(`${chiave}: tipi veri ${pc(prima ? quote(vecchia!).tipiVeri : undefined)} → ${pc(quote(nuova).tipiVeri)}`)
    } catch (e) { righe.push({ chiave, nome: chiave, esito: `errore: ${e instanceof Error ? e.message : String(e)}` }); console.log(`${chiave}: errore`) }
  }
  righe.sort((a, b) => (b.dopo?.tipiVeri ?? -1) - (a.dopo?.tipiVeri ?? -1))
  writeFileSync(join(uscita, 'confronto.json'), JSON.stringify(righe, null, 1))
  const meglio = righe.filter((r) => r.prima && r.dopo && r.dopo.tipiVeri > r.prima.tipiVeri + 0.01).length
  const peggio = righe.filter((r) => r.prima && r.dopo && r.dopo.tipiVeri < r.prima.tipiVeri - 0.01)
  const html = righe.map((r) => r.foto
    ? `<figure><img src="${esc(r.foto)}"><figcaption><b>${esc(r.nome)}</b><br>facce con un tipo vero ${pc(r.prima?.tipiVeri)} → <b>${pc(r.dopo?.tipiVeri)}</b> · da classificare ${pc(r.prima?.daClassificare)} → ${pc(r.dopo?.daClassificare)} · mai viste ${pc(r.dopo?.nonVisto)}${r.pezzi !== undefined ? ` · ${r.pezzi} pezzi nel Banco` : ''}${r.valida ? `<br><span class="g">il Banco la scarterebbe: ${esc(r.valida)}</span>` : ''}${!r.prima ? '<br><span class="tenue">nessuna scansione vecchia da confrontare</span>' : ''}</figcaption></figure>`
    : `<p class="tenue"><b>${esc(r.nome)}</b>: ${esc(r.esito)}</p>`).join('\n')
  writeFileSync(join(uscita, 'tavola.html'), `<!DOCTYPE html><html lang="it"><meta charset="utf-8"><title>Scansione vecchia e nuova</title>
<style>body{background:#16181c;color:#ddd;font:14px system-ui;margin:20px}figure{display:inline-block;margin:0 14px 22px 0;vertical-align:top;width:360px}img{width:360px;border:1px solid #333}.g{color:#f0c060}.tenue{color:#888}</style>
<h1>Pezzi del riconoscitore: scansione vecchia e nuova</h1><p>${righe.length} modelli, dal meglio diviso al peggiore (quota di facce con un tipo vero nella scansione nuova). Migliorano ${meglio}, peggiorano ${peggio.length}${peggio.length ? ` (${peggio.map((r) => esc(r.nome)).join(', ')})` : ''}. Per ogni modello: sopra la scansione vecchia, sotto la nuova; a sinistra di fronte, a destra di tre quarti. Un colore per tipo, grigio = da classificare, niente = mai visto.</p>
${html}</html>`)
  return righe
}

if (process.argv[1] && /confronta-scansioni\.ts$/.test(process.argv[1])) {
  const [vecchie, nuove, modelli, uscita, giro] = process.argv.slice(2)
  if (!vecchie || !nuove || !modelli || !uscita) { console.log('uso: node src/strumenti/confronta-scansioni.ts <proposte vecchie> <proposte nuove> <cartella modelli> <uscita> [giro.json]'); process.exit(2) }
  await confronta(vecchie, nuove, modelli, uscita, giro)
  console.log(`Tavola: ${join(uscita, 'tavola.html')}`)
}
