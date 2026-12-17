// Lettura degli strumenti SFZ della libreria «Campioni degli strumenti» (decisione D2 del distretto Suono: le capacità
// stanno dentro lo strumento SFZ, più il suo indice .json con i dati della resa). Solo quello che la libreria scrive:
// <control> default_path, <global>/<group>/<region> con sample, chiavi, fasce di velocità, tune, volume, loop,
// seq_length/seq_position per le alternanze dei colpi.

export interface Regione {
  file: string
  centro: number // pitch_keycenter (MIDI)
  basso: number; alto: number // lokey/hikey
  velMin: number; velMax: number // lovel/hivel
  tune: number // cent
  volume: number // dB
  ciclo: 'loop_continuous' | 'no_loop' | 'one_shot'
  cicloDa: number; cicloA: number // in campioni del file
  giro: number; posto: number // seq_length/seq_position (1/1 se non ci sono)
  rilascio: number // ampeg_release in secondi
}

/** Le note dell'indice .json della libreria: chiave «forza|midi». */
export interface NotaIndice {
  file: string; cent: number; cent_attacco: number; attacco: number; pieno: number; fine_tenuta: number; tenuta: number; volume_db: number
}
export interface Indice { nome: string; titolo: string; tipo: 'tenuto' | 'spegne' | 'colpi'; sr: number; credito: string; note?: Record<string, NotaIndice>; colpi?: Record<string, number> }

const nota = (v: string): number => {
  if (/^-?\d+$/.test(v)) return Number(v)
  const m = /^([a-gA-G])([#b]?)(-?\d+)$/.exec(v)
  if (!m) throw new Error(`Nota SFZ non valida: ${v}`)
  const base = { c: 0, d: 2, e: 4, f: 5, g: 7, a: 9, b: 11 }[m[1].toLowerCase() as 'c']
  return 12 * (Number(m[3]) + 1) + base + (m[2] === '#' ? 1 : m[2] === 'b' ? -1 : 0)
}

/** Legge il testo di un .sfz: le regioni con le impostazioni di <global> e <group> già applicate. */
export function leggiSfz(testo: string): { cartella: string; regioni: Regione[]; credito: string } {
  const credito = (/^\/\/\s*(.*)$/m.exec(testo)?.[1] ?? '').trim()
  const pulito = testo.replace(/\/\/.*$/gm, '')
  let cartella = ''
  const glob: Record<string, string> = {}, grp: Record<string, string> = {}
  const regioni: Regione[] = []
  let dove: 'control' | 'global' | 'group' | 'region' | null = null
  let reg: Record<string, string> | null = null
  const chiudi = () => { if (reg) regioni.push(fai({ ...glob, ...grp, ...reg })); reg = null }
  // intestazioni e coppie chiave=valore separate da spazi (i file della libreria non hanno spazi nei nomi)
  const pezzi = pulito.replace(/</g, ' <').replace(/>/g, '> ').split(/\s+/).filter(Boolean)
  for (const p of pezzi) {
    if (p.startsWith('<')) {
      chiudi(); dove = p.slice(1, -1) as unknown as typeof dove
      if (dove === 'group') for (const k of Object.keys(grp)) delete grp[k]
      if (dove === 'region') reg = {}
      continue
    }
    const i = p.indexOf('='), k = p.slice(0, i), v = p.slice(i + 1).trim()
    if (dove === 'control') { if (k === 'default_path') cartella = v }
    else if (dove === 'global') glob[k] = v
    else if (dove === 'group') grp[k] = v
    else if (dove === 'region' && reg) reg[k] = v
  }
  chiudi()
  return { cartella, regioni, credito }
}

function fai(o: Record<string, string>): Regione {
  const n = (k: string, d: number) => (o[k] === undefined ? d : Number(o[k]))
  const centro = o.pitch_keycenter !== undefined ? nota(o.pitch_keycenter) : o.key !== undefined ? nota(o.key) : 60
  const ciclo = (o.loop_mode ?? 'no_loop') as Regione['ciclo']
  return {
    file: o.sample, centro,
    basso: o.lokey !== undefined ? nota(o.lokey) : o.key !== undefined ? nota(o.key) : centro,
    alto: o.hikey !== undefined ? nota(o.hikey) : o.key !== undefined ? nota(o.key) : centro,
    velMin: n('lovel', 1), velMax: n('hivel', 127), tune: n('tune', 0), volume: n('volume', 0), ciclo,
    cicloDa: n('loop_start', 0), cicloA: n('loop_end', 0), giro: n('seq_length', 1), posto: n('seq_position', 1), rilascio: n('ampeg_release', 0.25),
  }
}
