// CONTROLLI DEI DATI IN INGRESSO: ricette e pennellate si controllano qui, prima di salvarle o di darle al motore.
import { TIPI_PENNELLATA, type Massa, type Pennellata, type Ricetta, type Tratto, type V3 } from '../forme/ricetta.ts'
import { ErroreComune } from './errori.ts'

const num = (x: unknown, min = -10, max = 10) => typeof x === 'number' && Number.isFinite(x) && x >= min && x <= max
const v3 = (x: unknown, min = -10, max = 10): x is V3 => Array.isArray(x) && x.length === 3 && x.every((v) => num(v, min, max))
const ID = /^[a-z0-9][a-z0-9-]{0,40}$/

function massa (m: unknown, ids: Set<string>): Massa {
  const x = m as Massa, no = (perche: string) => new ErroreComune(`Massa «${String(x?.id)}»: ${perche}`, 'BS-0003')
  if (!x || typeof x !== 'object' || typeof x.id !== 'string' || !ID.test(x.id)) throw no('id non valido')
  if (ids.has(x.id)) throw no('id ripetuto'); ids.add(x.id)
  if (typeof x.nome !== 'string' || !x.nome.trim()) throw no('senza nome')
  const pos = (v: unknown) => num(v, 0.0005, 2)
  if (x.tipo === 'ell') { if (!v3(x.C) || !v3(x.R) || !x.R.every(pos)) throw no('centro o semiassi non validi') } else if (x.tipo === 'fuso') {
    if (!v3(x.A) || !v3(x.B) || !pos(x.rw) || !pos(x.rd)) throw no('attacchi o misure non validi')
    if (Math.hypot(x.B[0] - x.A[0], x.B[1] - x.A[1], x.B[2] - x.A[2]) < 0.001) throw no('attacchi coincidenti')
    if (x.fronte != null && !v3(x.fronte)) throw no('fronte non valido')
  } else if (x.tipo === 'caps') { if (!v3(x.A) || !v3(x.B) || !pos(x.r)) throw no('capsula non valida') } else throw no('tipo sconosciuto')
  if (x.n != null && !num(x.n, 1, 8)) throw no('rotondità fuori misura')
  if (x.k != null && !num(x.k, 0, 0.2)) throw no('raccordo fuori misura')
  if (x.parole != null && (!Array.isArray(x.parole) || !x.parole.every((p) => typeof p === 'string' && p.length >= 3 && p.length <= 30))) throw no('parole non valide')
  return x
}

/** Una ricetta dello scultore: formato, griglia, tagli, volumi di base e masse. Torna la stessa ricetta, controllata. */
export function ricetta (x: unknown): Ricetta {
  const r = x as Ricetta
  if (!r || typeof r !== 'object' || r.formato !== 'scultura-ricetta/1') throw new ErroreComune('Ricetta di formato sconosciuto (serve scultura-ricetta/1)', 'BS-0001')
  if (typeof r.nome !== 'string' || !r.nome.trim() || r.nome.length > 120) throw new ErroreComune('Ricetta senza nome', 'BS-0001')
  const g = r.griglia
  if (!g || !v3(g.lo) || !Array.isArray(g.n) || g.n.length !== 3 || !num(g.passo, 0.001, 0.1)) throw new ErroreComune('Griglia mancante o non valida', 'BS-0002')
  if (r.simmetrica != null && typeof r.simmetrica !== 'boolean') throw new ErroreComune('«simmetrica» non valido', 'BS-0001')
  if (r.volume != null && (typeof r.volume !== 'object' || typeof r.volume.file !== 'string' || !/^[a-z0-9-]{1,40}\.bin$/.test(r.volume.file))) throw new ErroreComune('Volume non valido', 'BS-0001')
  if (r.raccordo != null && !num(r.raccordo, 0, 0.2)) throw new ErroreComune('Raccordo fuori misura', 'BS-0001')
  if (r.argilla != null && (!num(r.argilla.passate, 0, 10) || !num(r.argilla.forza, 0, 1))) throw new ErroreComune('Passata d\'amalgama non valida', 'BS-0001')
  if (r.tagli != null && (!Array.isArray(r.tagli) || !r.tagli.every((t) => (t.tipo === 'sotto' || t.tipo === 'sopra') && num(t.z) && (t.oltreX == null || num(t.oltreX))))) throw new ErroreComune('Tagli non validi', 'BS-0001')
  if (!Array.isArray(r.base) || !Array.isArray(r.masse) || r.base.length + r.masse.length > 400) throw new ErroreComune('Volumi di base o masse mancanti', 'BS-0001')
  const ids = new Set<string>(); r.base.forEach((m) => massa(m, ids)); r.masse.forEach((m) => massa(m, ids))
  return r
}

/** Una pennellata: tipo conosciuto, centro e raggio sensati, e i dati che il suo strumento usa. */
export function pennellata (x: unknown): Pennellata {
  const d = x as Pennellata, no = (perche: string) => new ErroreComune(`Pennellata non valida: ${perche}`, 'BS-0006')
  if (!d || typeof d !== 'object' || !(TIPI_PENNELLATA as readonly string[]).includes(d.t)) throw no('tipo sconosciuto')
  if (d.t === 'maschera-tutta') { if (d.modo !== 'svuota' && d.modo !== 'inverti') throw no('modo della maschera'); return d }
  if (!v3(d.p) || !num(d.r, 0.001, 0.3) || !num(d.f, 0, 1)) throw no('centro, raggio o forza')
  for (const k of ['n', 'v', 'dir', 'q'] as const) if (d[k] != null && !v3(d[k])) throw no(k)
  if ((d.t === 'tira' || d.t === 'maniglia') && !d.v) throw no('manca lo spostamento')
  if (d.t === 'maniglia' && (!Array.isArray(d.zona) || !d.zona.length || d.zona.length > 500 || !d.zona.every((q) => v3(q)))) throw no('zona')
  if (d.t === 'proboscide' && !d.q) throw no('manca il punto d\'arrivo')
  if (d.t === 'stendi' && (!d.dir || !num(d.passo, 0, 1))) throw no('direzione della spatola')
  if ((d.t === 'spigolo' || d.t === 'taglio' || d.t === 'appiattisci' || d.t === 'argilla') && !d.n) throw no('manca la normale')
  return d
}

export function tratti (x: unknown): Tratto[] {
  if (!Array.isArray(x) || x.length > 20000) throw new ErroreComune('Ritocchi non validi', 'BS-0006')
  return x.map((tr) => { if (!Array.isArray(tr) || tr.length > 5000) throw new ErroreComune('Tratto non valido', 'BS-0006'); return tr.map(pennellata) })
}
