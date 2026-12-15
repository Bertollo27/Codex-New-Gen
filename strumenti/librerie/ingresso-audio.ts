// RIEMPIE L'INGRESSO AUDIO (Nico 15/12/2026: «vorrei avere tutti i brani, compresi quelli scaricati per la versione
// precedente, e gli effetti audio… fai tu la scrematura grossa»). Uso:
//   node strumenti/librerie/ingresso-audio.ts <cartella dati di NG> <fonte> [<fonte>…]
// Una fonte è una di queste:
//   voci:<file.json>                  elenco già pronto [{ file, titolo, autore, licenza, fonte, tag?, categoria?, id? }]
//                                      (i percorsi relativi partono dalla cartella del file); servizio = nome del file
//   cartella:<dir>|<servizio>|<licenza>|<autore>   tutti gli audio di una cartella con la stessa licenza (es. musica nostra CC0)
//   codex-prima:<cartella suoni>       l'archivio suoni del Codex di prima (catalogo con licenze e autori)
// Ogni audio si analizza (analizzatore del back), si confronta coi doppioni (impronta del contenuto) e passa la
// scrematura grossa; poi entra in dati/ingresso-audio/indice.json, dove la pagina lo mostra da ascoltare. Si può
// rilanciare: le voci già presenti (e le decisioni di Nico) restano.

import { createHash } from 'node:crypto'
import { existsSync, mkdirSync, readFileSync, readdirSync, statSync, writeFileSync } from 'node:fs'
import { basename, dirname, extname, isAbsolute, join, resolve } from 'node:path'
import { analizzaAudio } from '../../server/librerie/analisi-audio.ts'
import { FILE_INGRESSO, proposta, screma } from '../../server/librerie/ingresso-audio.ts'
import type { AnalisiAudio, VoceIngresso } from '../../condiviso/tipi.ts'

const [datiArg, ...fonti] = process.argv.slice(2)
if (!datiArg || !fonti.length) { console.error('Uso: node strumenti/librerie/ingresso-audio.ts <cartella dati> <fonte> [<fonte>…]'); process.exit(1) }
const DATI = resolve(datiArg)
const AUDIO = ['.mp3', '.ogg', '.oga', '.wav', '.flac', '.opus', '.m4a']
interface Grezza { file: string; titolo: string; autore: string; licenza: string; fonte: string; tag: string[]; categoria: string | null; id: string; servizio: string }
const tutti = (d: string): string[] => readdirSync(d).flatMap((n) => { const p = join(d, n); return statSync(p).isDirectory() ? tutti(p) : [p] })
const testo = (x: unknown) => typeof x === 'string' ? x : x === undefined || x === null ? '' : String(x)
const lista = (x: unknown) => Array.isArray(x) ? x.map(testo).filter(Boolean) : typeof x === 'string' ? x.split(/[,;]/).map((t) => t.trim()).filter(Boolean) : []

function daVoci(f: string): Grezza[] {
  const base = dirname(resolve(f)), servizio = basename(f, extname(f))
  return (JSON.parse(readFileSync(f, 'utf8')) as Record<string, unknown>[]).map((v, i) => {
    const file = testo(v.file)
    return { file: isAbsolute(file) ? file : join(base, file), titolo: testo(v.titolo) || basename(file, extname(file)), autore: testo(v.autore), licenza: testo(v.licenza), fonte: testo(v.fonte), tag: lista(v.tag), categoria: testo(v.categoria) || null, id: testo(v.id) || String(i), servizio }
  })
}
function daCartella(spec: string): Grezza[] {
  const [dir, servizio, licenza, autore] = spec.split('|')
  return tutti(resolve(dir)).filter((f) => AUDIO.includes(extname(f).toLowerCase())).map((f) => ({ file: f, titolo: basename(f, extname(f)).replace(/[-_]+/g, ' '), autore: autore ?? '', licenza: licenza ?? '', fonte: '', tag: [], categoria: null, id: f.slice(resolve(dir).length + 1).replace(/\\/g, '/'), servizio: servizio || basename(dir) }))
}
function daCodexPrima(dir: string): Grezza[] {
  // il Codex di prima: indice.json = { suoni: { tipo: [voci] }, musica: { titolo: [voci] } } con file, nome, autore,
  // licenza, link; libreria.json = { voci: [{ id, categoria, rif }] } dà la categoria (rif = chiave dell'indice)
  const indice = JSON.parse(readFileSync(join(dir, 'indice.json'), 'utf8')) as Record<string, Record<string, Record<string, unknown>[]>>
  const libreria = existsSync(join(dir, 'libreria.json')) ? JSON.parse(readFileSync(join(dir, 'libreria.json'), 'utf8')) as { voci?: { categoria?: string; rif?: string }[] } : {}
  const categoria = new Map((libreria.voci ?? []).map((v) => [v.rif ?? '', v.categoria ?? '']))
  const voci: Grezza[] = []
  for (const [gruppo, perChiave] of Object.entries(indice)) for (const [chiave, elenco] of Object.entries(perChiave ?? {})) for (const v of Array.isArray(elenco) ? elenco : [elenco]) {
    const file = testo(v.file)
    if (!file) continue
    voci.push({
      file: join(dir, 'file', file), titolo: gruppo === 'musica' ? testo(v.nome) || chiave : `${chiave.replace(/-/g, ' ')} · ${testo(v.nome)}`, autore: testo(v.autore).replace(/\s*\(incompetech\.com\)/i, ''),
      licenza: testo(v.licenza), fonte: testo(v.link), tag: [chiave.replace(/-/g, ' '), ...(gruppo === 'musica' ? ['music'] : [])],
      // i suoni del Codex di prima (anche i sottofondi lunghi) sono effetti: senza categoria propria vanno in «ambiente»
      categoria: gruppo === 'musica' ? 'musica' : categoria.get(chiave) || 'ambiente', id: file, servizio: 'Codex di prima',
    })
  }
  return voci
}

const grezze: Grezza[] = fonti.flatMap((f) => f.startsWith('voci:') ? daVoci(f.slice(5)) : f.startsWith('cartella:') ? daCartella(f.slice(9)) : f.startsWith('codex-prima:') ? daCodexPrima(f.slice(12)) : (console.error(`Fonte sconosciuta: ${f}`), []))
mkdirSync(join(DATI, 'ingresso-audio'), { recursive: true })
const fileIndice = join(DATI, FILE_INGRESSO)
const indice: VoceIngresso[] = existsSync(fileIndice) ? JSON.parse(readFileSync(fileIndice, 'utf8')) : []
const perImpronta = new Map<string, string>()
for (const v of indice) perImpronta.set(v.id, v.titolo)
let nuove = 0
const conta: Record<string, number> = {}
for (const g of grezze) {
  if (!existsSync(g.file) || !AUDIO.includes(extname(g.file).toLowerCase())) { conta['file mancante'] = (conta['file mancante'] ?? 0) + 1; continue }
  // l'id è l'impronta del contenuto: lo stesso audio con due nomi è un doppione
  const id = createHash('sha1').update(readFileSync(g.file)).digest('hex').slice(0, 16)
  const gia = indice.find((v) => v.id === id && v.servizio === g.servizio && v.idFonte === g.id)
  if (gia) {
    // già caricata: se Nico non l'ha ancora decisa si aggiornano categoria e proposta (regole migliorate nel frattempo)
    if (!gia.decisione) { gia.categoria = g.categoria; gia.proposta = proposta(g, gia.durata) }
    continue
  }
  const doppione = perImpronta.get(id) ?? null
  let m: AnalisiAudio | null = null, errore = ''
  try { m = await analizzaAudio(g.file) } catch (e) { errore = (e as Error).message }
  const scrematura = screma(g, m, errore, doppione)
  indice.push({
    id: doppione ? `${id}-${nuove}` : id, idFonte: g.id, file: g.file, servizio: g.servizio, titolo: g.titolo, autore: g.autore, licenza: g.licenza, fonte: g.fonte, tag: g.tag, categoria: g.categoria,
    durata: m?.durata ?? null, lufs: m?.lufs ?? null, proposta: proposta(g, m?.durata ?? null), analisi: m?.righe ?? [], scrematura, decisione: null,
  })
  if (!doppione) perImpronta.set(id, g.titolo)
  nuove++
  const k = scrematura ? scrematura.replace(/ \(.*$|«.*$/, '').trim() : 'da ascoltare'
  conta[k] = (conta[k] ?? 0) + 1
  if (nuove % 25 === 0) writeFileSync(fileIndice, JSON.stringify(indice, null, 1)) // si può fermare e riprendere
}
writeFileSync(fileIndice, JSON.stringify(indice, null, 1))
console.log(`Ingresso audio: ${nuove} nuove su ${grezze.length} · ${Object.entries(conta).map(([k, n]) => `${k} ${n}`).join(' · ')}`)
const da = indice.filter((v) => !v.scrematura && !v.decisione)
console.log(`Da ascoltare: ${da.length} (${da.filter((v) => v.proposta === 'brano').length} brani, ${da.filter((v) => v.proposta === 'effetto').length} effetti)`)
