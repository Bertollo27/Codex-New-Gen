// TAGLIO NEL SOLCO SU TUTTI I MODELLI ANALIZZATI (Nico 22/12 02:40: «lancialo a script su tutti i modelli analizati»).
// Due tempi, così non si perde lavoro:
//   calcola  — si può fare col Banco aperto: legge i fascicoli senza toccarli, un modello alla volta, e scrive in
//              <dati>/taglio-nel-solco/ il risultato di ogni modello, le foto prima/dopo e la tavola.html con tutti.
//   applica  — solo col Banco chiuso: copia datata dei dati, poi per ogni modello mette le zone nuove nel fascicolo
//              con l'azione banco.colore, solo se le zone non sono cambiate dopo il calcolo.
// I pezzi toccati da Nico restano (src/colore/rifai.ts). Si rilancia quando il riconoscitore manda scansioni nuove:
// i modelli già fatti con quella scansione si saltano.
//
//   node src/strumenti/taglio-tutti.ts "D:\Banco di Dissezione" calcola [--solo <codice>]
//   node src/strumenti/taglio-tutti.ts "D:\Banco di Dissezione" applica
import { execFileSync } from 'node:child_process'
import { existsSync, mkdirSync, readdirSync, readFileSync, writeFileSync } from 'node:fs'
import { basename, join } from 'node:path'
import { catena, leggi, leggiVoce } from '../../../comune/src/fascicolo.ts'
import { fileModello } from '../../../comune/src/libreria.ts'
import { copiaCheProtegge, copiaDatata } from '../../../comune/src/copie.ts'
import { contesto } from '../archivio/archivio.ts'
import { esegui } from '../archivio/azioni.ts'
import { spacchetta, testoInByte } from '../colore/bitset.ts'
import type { ZoneColore } from '../colore/forme.ts'
import { NON_VISTO, pezziDaProposta, propostaValida, type PezziProposta } from '../colore/proposta.ts'
import { chiaveTaglio, rifaiTaglio } from '../colore/rifai.ts'
import { catenaNelSolco } from '../colore/solco.ts'
import { salda } from '../colore/superficie.ts'
import { coloreDi, disegna, nuova, png, rettangolo, type Immagine } from './foto.ts'
import { chiaveDi } from '../archivio/ponte.ts'
import type { EsitoCatena } from '../colore/solco.ts'
import { leggiModello, triangoliMondo } from '../modello/carica.ts'

export const CARTELLA = 'taglio-nel-solco'

/** Il .glb senza immagini né trame: in node three non le sa leggere, e per le forme non servono. */
export function senzaTrame (b: Uint8Array): Uint8Array {
  const v = new DataView(b.buffer, b.byteOffset, b.byteLength)
  if (v.getUint32(0, true) !== 0x46546c67) return b
  const lj = v.getUint32(12, true), j = JSON.parse(new TextDecoder().decode(b.subarray(20, 20 + lj)))
  delete j.images; delete j.textures; delete j.samplers
  for (const m of j.materials ?? []) {
    for (const k of Object.keys(m)) if (/Texture$/.test(k)) delete m[k]
    const pbr = m.pbrMetallicRoughness; if (pbr) for (const k of Object.keys(pbr)) if (/Texture$/.test(k)) delete pbr[k]
    delete m.extensions
  }
  let t = new TextEncoder().encode(JSON.stringify(j)); const pad = (4 - t.length % 4) % 4
  if (pad) { const q = new Uint8Array(t.length + pad).fill(0x20); q.set(t); t = q }
  const resto = b.subarray(20 + lj), out = new Uint8Array(20 + t.length + resto.length), w = new DataView(out.buffer)
  w.setUint32(0, 0x46546c67, true); w.setUint32(4, 2, true); w.setUint32(8, out.length, true); w.setUint32(12, t.length, true); w.setUint32(16, 0x4e4f534a, true)
  out.set(t, 20); out.set(resto, 20 + t.length)
  return out
}

interface Riassunto { codice: string; nome: string; esito: string; secondi?: number; punteggio?: number; studio?: boolean; tolti?: number; tenuti?: string[]; messi?: number; daGuardare?: string[]; ceduti?: number; foto?: string }

/**
 * Quanto è riuscito il taglio, da 0 a 1: il solco medio dei tagli (pesato sui triangoli) moltiplicato per la quota dei
 * triangoli che avevano un tipo e lo tengono (non finiscono «da classificare» o in nessun pezzo), meno la quota dei
 * tagli «da guardare». Il pc2 22/12: col solo solco un modello che perdeva mezze ali prendeva 0,99. Serve solo a
 * mettere in fila la tavola.
 */
export function punteggio (esiti: EsitoCatena[], prima?: Uint8Array, dopo?: Uint8Array, tipi?: string[]): number {
  let n = 0, s = 0, g = 0
  for (const e of esiti) { n += e.n; s += e.n * (e.solco ? e.solco[1] : 0); if (e.daGuardare) g += e.n }
  let tiene = 1
  if (prima && dopo && tipi) {
    const DC = tipi.indexOf('da_classificare'), vero = (x: number) => x !== NON_VISTO && x !== DC && x < tipi.length
    let a = 0, b = 0
    for (let t = 0; t < prima.length; t++) if (vero(prima[t])) { a++; if (vero(dopo[t])) b++ }
    tiene = a ? b / a : 1
  }
  return n ? +Math.max(0, (s / n) * tiene - g / n).toFixed(3) : 0
}

/** La foto prima/dopo: sopra la scansione grezza, sotto dopo il taglio; di fronte e di tre quarti; un colore per tipo. */
export function fotoPrimaDopo (tri: Float32Array, prima: (t: number) => [number, number, number] | null, dopo: (t: number) => [number, number, number] | null): Immagine {
  const L = 360, A = 520, im = nuova(L * 2, A * 2)
  disegna(im, tri, prima, 0, [0, 0, L, A]); disegna(im, tri, prima, 35, [L, 0, L, A])
  disegna(im, tri, dopo, 0, [0, A, L, A]); disegna(im, tri, dopo, 35, [L, A, L, A])
  rettangolo(im, 0, A - 1, L * 2, 2, [200, 200, 200])
  return im
}

async function calcolaUno (dati: string, codice: string, uscita: string): Promise<Riassunto> {
  const ctx = contesto(dati), x = leggi(ctx, codice), nome = x.nomi[0] ?? codice, t0 = Date.now()
  const st = (v: string) => catena(ctx, codice).find((s) => s.voce === v)?.stato ?? 'manca'
  if (st('pezzi_proposta') === 'manca') return { codice, nome, esito: 'senza scansione' }
  if (st('colore') === 'manca') return { codice, nome, esito: 'mai aperto in «Zone e pezzi»: il taglio lo fa il Banco all\'apertura' }
  const q = leggiVoce(ctx, { codice, voce: 'pezzi_proposta' }), z = leggiVoce(ctx, { codice, voce: 'colore' })
  const z0 = z.dati as ZoneColore, prop = q.dati as PezziProposta
  if (z0.applicate?.includes(chiaveTaglio(q.contenuto))) return { codice, nome, esito: 'già fatto con questa scansione' }
  const f = fileModello(ctx, codice)
  if (!/\.(glb|gltf)$/i.test(f)) return { codice, nome, esito: `formato ${basename(f)} non letto dallo script` }
  const m = await leggiModello(basename(f), senzaTrame(new Uint8Array(readFileSync(f))))
  const tri = triangoliMondo(m.oggetto), nt = tri.length / 9
  if (prop.facce !== nt || z0.triangoli !== nt) return { codice, nome, esito: `scansione per ${prop.facce} triangoli, modello ${nt}: saltato` }
  const c = catenaNelSolco(salda(tri), prop)
  const nuovi = pezziDaProposta(c.proposta, 60, c.dubbi), e = rifaiTaglio(z0, nuovi, q.contenuto)
  const dir = join(uscita, codice); mkdirSync(dir, { recursive: true })
  writeFileSync(join(dir, 'risultato.json'), JSON.stringify({ formato: 'taglio-rifatto/1', codice, nome, base: z.firma, zone: e.zone }))
  writeFileSync(join(dir, 'esiti.json'), JSON.stringify({ esiti: c.esiti, tolti: e.tolti, tenuti: e.tenuti, messi: e.messi, daGuardare: e.daGuardare, ceduti: e.ceduti }, null, 1))
  // foto: sopra la scansione grezza, sotto dopo il taglio; di fronte e di tre quarti; un colore per tipo
  const lab = testoInByte(prop.lab, nt), tipoPrima = (t: number) => lab[t] === NON_VISTO ? null : coloreDi(prop.tipi[lab[t]])
  const dopo = new Int16Array(nt).fill(-1), nomiTipo: string[] = []
  for (const zz of e.zone.zone) {
    if (!zz.corpo) continue
    const tipo = String(zz.passi[0]?.tipo ?? zz.nome.split(' · ')[0]); let k = nomiTipo.indexOf(tipo); if (k < 0) k = nomiTipo.push(tipo) - 1
    const ff = spacchetta(zz.facce, nt); for (let t = 0; t < nt; t++) if (ff[t]) dopo[t] = k
  }
  const tipoDopo = (t: number): [number, number, number] | null => dopo[t] < 0 ? [45, 45, 50] : coloreDi(nomiTipo[dopo[t]])
  writeFileSync(join(dir, 'prima-dopo.png'), png(fotoPrimaDopo(tri, tipoPrima, tipoDopo)))
  return { codice, nome, esito: 'calcolato', punteggio: punteggio(c.esiti, lab, testoInByte(c.proposta.lab, nt), prop.tipi), secondi: +((Date.now() - t0) / 1000).toFixed(1), tolti: e.tolti, tenuti: e.tenuti, messi: e.messi, daGuardare: e.daGuardare, ceduti: e.ceduti, foto: `${codice}/prima-dopo.png` }
}

/** Tutti i file sotto una cartella (ricorsivo). */
export function tutti (d: string, out: string[] = []): string[] {
  for (const n of readdirSync(d, { withFileTypes: true })) { const p = join(d, n.name); if (n.isDirectory()) tutti(p, out); else out.push(p) }
  return out
}

/** Il .glb di un modello studio: il nome del file, o una delle sue cartelle, comincia con la chiave; vince quello coi triangoli giusti. */
export async function trovaModello (glb: string[], chiave: string, facce: number): Promise<{ tri: Float32Array; nome: string } | null> {
  const candidati = glb.filter((f) => chiaveDi(basename(f)).startsWith(chiave) || f.split(/[\\/]/).slice(-4, -1).some((d) => chiaveDi(d).startsWith(chiave) || chiaveDi(d).includes(`_${chiave}`)))
  for (const f of candidati) {
    const m = await leggiModello(basename(f), senzaTrame(new Uint8Array(readFileSync(f)))), t = triangoliMondo(m.oggetto)
    if (t.length / 9 === facce) return { tri: t, nome: basename(f) }
  }
  return null
}

/**
 * I MODELLI STUDIO (fuori dal Banco): ogni <chiave>.pezzi_proposta.json della cartella delle proposte col suo .glb
 * della cartella dei modelli (il nome del file, o la sua cartella, comincia con la chiave; a pari merito vince quello
 * coi triangoli giusti). Solo lettura: foto ed esiti vanno in <uscita>/studio-<chiave>/.
 */
async function calcolaStudio (proposte: string, modelli: string, uscita: string): Promise<Riassunto[]> {
  const glb = tutti(modelli).filter((f) => /\.glb$/i.test(f)), r: Riassunto[] = []
  for (const fp of tutti(proposte).filter((f) => f.endsWith('.pezzi_proposta.json'))) {
    const chiave = basename(fp).replace('.pezzi_proposta.json', ''), codice = `studio-${chiave}`, t0 = Date.now()
    try {
      const fatto = join(uscita, codice, 'riassunto.json'), vecchio = existsSync(fatto) ? JSON.parse(readFileSync(fatto, 'utf8')) as Riassunto & { v?: number } : null
      if (vecchio?.v === 2) { r.push(vecchio); console.log(`${chiave}: già fatto`); continue }
      let prop: PezziProposta
      try { prop = propostaValida(JSON.parse(readFileSync(fp, 'utf8'))) } catch (e) { const x = { codice, nome: chiave, esito: `proposta non valida per il Banco: ${e instanceof Error ? e.message : String(e)}`, studio: true }; r.push(x); console.log(`${chiave}: ${x.esito}`); continue }
      const m = await trovaModello(glb, chiave, prop.facce)
      if (!m) { const x = { codice, nome: chiave, esito: `modello non trovato con ${prop.facce} triangoli: la proposta non combacia più`, studio: true }; r.push(x); console.log(`${chiave}: ${x.esito}`); continue }
      const tri = m.tri, nome = m.nome
      const nt = prop.facce, c = catenaNelSolco(salda(tri), prop), nuovi = pezziDaProposta(c.proposta, 60, c.dubbi)
      const dir = join(uscita, codice); mkdirSync(dir, { recursive: true })
      const lab = testoInByte(prop.lab, nt), dopo = testoInByte(c.proposta.lab, nt)
      const col = (b: Uint8Array) => (t: number): [number, number, number] | null => b[t] === NON_VISTO ? null : b[t] >= prop.tipi.length ? [45, 45, 50] : coloreDi(prop.tipi[b[t]])
      writeFileSync(join(dir, 'prima-dopo.png'), png(fotoPrimaDopo(tri, col(lab), col(dopo))))
      const daGuardare = nuovi.filter((p) => p.nome.endsWith('da guardare')).map((p) => p.nome)
      const x: Riassunto = { codice, nome, esito: 'calcolato (modello studio, fuori dal Banco)', studio: true, punteggio: punteggio(c.esiti, lab, dopo, prop.tipi), secondi: +((Date.now() - t0) / 1000).toFixed(1), tolti: 0, tenuti: [], messi: nuovi.length, daGuardare, ceduti: 0, foto: `${codice}/prima-dopo.png` }
      writeFileSync(join(dir, 'esiti.json'), JSON.stringify({ esiti: c.esiti, pezzi: nuovi.map((p) => ({ nome: p.nome, triangoli: p.facce.reduce((a, b) => a + b, 0) })) }, null, 1))
      writeFileSync(join(dir, 'riassunto.json'), JSON.stringify({ ...x, v: 2 }))
      r.push(x); console.log(`${chiave}: ${x.secondi} s, punteggio ${x.punteggio}, ${x.messi} pezzi, da guardare ${daGuardare.length}`)
    } catch (e) { const x = { codice, nome: chiave, esito: `errore: ${e instanceof Error ? e.message : String(e)}`, studio: true }; r.push(x); console.log(`${chiave}: ${x.esito}`) }
  }
  return r
}

const esc = (s: string) => s.replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]!)

function tavola (uscita: string, r: Riassunto[]) {
  const tipi = new Set<string>()
  r = [...r].sort((a, b) => (b.punteggio ?? -1) - (a.punteggio ?? -1))
  const righe = r.map((x) => x.foto
    ? `<figure><img src="${esc(x.foto)}"><figcaption><b>${esc(x.nome)}</b> · riuscita ${Math.round((x.punteggio ?? 0) * 100)}% · ${x.secondi} s<br>${x.studio ? `${x.messi} pezzi (modello studio: si vede nel Banco quando lo apri)` : `${x.messi} pezzi nuovi, ${x.tolti} grezzi tolti, ${x.tenuti!.length} tuoi tenuti${x.ceduti ? ` (${x.ceduti.toLocaleString('it')} triangoli lasciati ai tuoi)` : ''}`}<br>${x.daGuardare!.length ? `<span class="g">da guardare: ${x.daGuardare!.map(esc).join(', ')}</span>` : 'nessuno da guardare'}</figcaption></figure>`
    : `<p class="tenue"><b>${esc(x.nome)}</b>: ${esc(x.esito)}</p>`).join('\n')
  for (const x of r) for (const d of x.daGuardare ?? []) tipi.add(d)
  writeFileSync(join(uscita, 'tavola.html'), `<!DOCTYPE html><html lang="it"><meta charset="utf-8"><title>Taglio nel solco: prima e dopo</title>
<style>body{background:#16181c;color:#ddd;font:14px system-ui;margin:20px}figure{display:inline-block;margin:0 14px 22px 0;vertical-align:top;width:360px}img{width:360px;border:1px solid #333}.g{color:#f0c060}.tenue{color:#888}</style>
<h1>Taglio nel solco su tutti i modelli</h1><p>Dal più riuscito al peggiore (riuscita = solco medio dei tagli meno la quota «da guardare»). Per ogni modello: sopra la scansione grezza, sotto dopo il taglio; a sinistra di fronte, a destra di tre quarti. Un colore per tipo (grigio = da classificare, scuro = in nessun pezzo).</p>
${righe}</html>`)
}

export async function bancoAperto (): Promise<boolean> {
  if (process.platform !== 'win32') return false
  const o = execFileSync('tasklist', ['/FI', 'IMAGENAME eq Banco di Dissezione.exe', '/NH'], { encoding: 'utf8' })
  return /Banco di Dissezione\.exe/i.test(o)
}

async function principale () {
  const [dati, cosa, ...resto] = process.argv.slice(2)
  if (!dati || !['calcola', 'applica', 'studio'].includes(cosa)) { console.log('uso: node src/strumenti/taglio-tutti.ts <cartella dati> calcola|applica [--solo <codice>]\n     node src/strumenti/taglio-tutti.ts <cartella dati> studio <cartella proposte> <cartella modelli>'); process.exit(2) }
  const uscita = join(dati, CARTELLA), solo = resto.includes('--solo') ? resto[resto.indexOf('--solo') + 1] : null
  mkdirSync(uscita, { recursive: true })
  if (cosa === 'studio') {
    const [proposte, modelli] = resto
    if (!proposte || !modelli) { console.log('studio: servono la cartella delle proposte e quella dei modelli'); process.exit(2) }
    const studio = await calcolaStudio(proposte, modelli, uscita)
    const banco = existsSync(join(uscita, 'riassunto.json')) ? (JSON.parse(readFileSync(join(uscita, 'riassunto.json'), 'utf8')) as Riassunto[]).filter((x) => !x.studio) : []
    const tuttiR = banco.concat(studio); writeFileSync(join(uscita, 'riassunto.json'), JSON.stringify(tuttiR, null, 1)); tavola(uscita, tuttiR)
    console.log(`Tavola: ${join(uscita, 'tavola.html')}`)
    return
  }
  const codici = readdirSync(join(dati, 'fascicoli')).filter((c) => existsSync(join(dati, 'fascicoli', c, 'fascicolo.json')) && (!solo || c === solo))
  if (cosa === 'calcola') {
    const r: Riassunto[] = []
    for (const codice of codici) {
      let x: Riassunto
      try { x = await calcolaUno(dati, codice, uscita) } catch (e) { x = { codice, nome: codice, esito: `errore: ${e instanceof Error ? e.message : String(e)}` } }
      r.push(x); console.log(`${x.nome} (${codice}): ${x.esito}${x.secondi ? ` in ${x.secondi} s, ${x.messi} pezzi, da guardare ${x.daGuardare!.length}` : ''}`)
    }
    const studio = existsSync(join(uscita, 'riassunto.json')) ? (JSON.parse(readFileSync(join(uscita, 'riassunto.json'), 'utf8')) as Riassunto[]).filter((x) => x.studio) : []
    const tuttiR = r.concat(studio); writeFileSync(join(uscita, 'riassunto.json'), JSON.stringify(tuttiR, null, 1)); tavola(uscita, tuttiR)
    console.log(`Tavola: ${join(uscita, 'tavola.html')}`)
    return
  }
  if (await bancoAperto()) { console.log('Il Banco è aperto: chiudilo prima di applicare. Non ho toccato niente.'); process.exit(1) }
  let copia: string
  try { copia = copiaCheProtegge(await copiaDatata(dati, 'prima del taglio nel solco', { escludi: ['riconoscitore', 'modello', CARTELLA] })) } catch (x) { console.log(x instanceof Error ? x.message : String(x)); process.exit(1) }
  console.log('Copia datata (nuova, o l\'ultima se niente è cambiato):', copia)
  const ctx = contesto(dati)
  for (const codice of codici) {
    const f = join(uscita, codice, 'risultato.json'); if (!existsSync(f)) continue
    const r = JSON.parse(readFileSync(f, 'utf8')) as { nome: string; base: string; zone: ZoneColore }
    try {
      const z = leggiVoce(ctx, { codice, voce: 'colore' })
      if (z.firma !== r.base) { console.log(`${r.nome}: le zone sono cambiate dopo il calcolo, rilancia «calcola». Saltato.`); continue }
      esegui(ctx, 'banco.colore', { codice, zone: r.zone }); console.log(`${r.nome}: applicato`)
    } catch (e) { console.log(`${r.nome}: errore ${e instanceof Error ? e.message : String(e)}`) }
  }
}

if (process.argv[1] && /taglio-tutti\.ts$/.test(process.argv[1])) await principale()
