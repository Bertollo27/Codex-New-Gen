// La piantina di un edificio, livello per livello dall'alto in basso. La pianta casuale è quella del randomizzatore di
// edifici di ottobre (Codex di prima, condiviso/edifici-casuali.ts): rettangolo diviso a metà più volte (BSP), corridoio
// negli edifici grandi, porte ad albero che toccano tutte le stanze (più qualcuna in più), ingresso sulla strada,
// finestre sui muri esterni lontano dalle porte, crolli e buchi nei diroccati; i sotterranei hanno stanze unite da
// corridoi a gomito. Qui in metri (una cella = 1 m). Ogni stanza si personalizza (tipo, nome, pavimento, finestre),
// come nel pannello «Stanze» di Quick Housing; «Rifai» cambia il seme della pianta di quel livello.
import type { AperturaBM, PiantaBM, PuntoM, StanzaBM } from '../../../../condiviso/tipi.ts'
import type { Edificio } from './genera.ts'
import { FUNZ, type Stanze } from './tabelle.ts'
import { limita, rng } from './geometria.ts'

export const CONDIZIONI = ['lussuoso', 'comune', 'povero', 'sporco', 'diroccato', 'abbandonato']
export const PAVIMENTI: Record<string, { nome: string; colore: string }> = {
  legno: { nome: 'Assi di legno', colore: '#e6d3b0' }, pietra: { nome: 'Lastre di pietra', colore: '#d4cec3' }, nobile: { nome: 'Marmo e parquet', colore: '#efe6d6' },
  terra: { nome: 'Terra battuta', colore: '#cdb894' }, paglia: { nome: 'Paglia', colore: '#e3d08f' }, cotto: { nome: 'Cotto', colore: '#dcae8f' },
}
const SENZA_FINESTRE = /cantina|dispensa|prigione|cella|tesoro|cripta|ossario|reliquiario|pozzo|cunicolo|nascosta|cisterna|galleria|antro|botti|carbonaia|deposito interrato|buca|ingranaggi|letamaio|granaio interrato|laboratorio$|corridoio/i
function fondoDi(nome: string, sotto: boolean, ricco: boolean): string {
  if (/stalla|box|fien|fieno|selleria|letamaio|soppalco|granaio/i.test(nome)) return 'paglia'
  if (sotto || /cripta|ossario|navata|altare|prigione|guardia|armeria|fucina|vasche|cella|pozzo/i.test(nome)) return 'pietra'
  if (/cucina|focolare|forno/i.test(nome)) return 'cotto'
  if (ricco || /salone|biblioteca|atrio|camera padronale|studio/i.test(nome)) return 'nobile'
  return 'legno'
}

interface Livello { k: 'sup' | 'pt' | 'cantina' | 'sott'; n: number; j: number; nome: string }
export function livelli(e: Edificio): Livello[] {
  const o: Livello[] = []
  for (let i = e.piani - 1; i >= 1; i--) o.push({ k: 'sup', n: i, j: 0, nome: i === e.piani - 1 && e.piani > 2 ? `Piano ${i} (ultimo)` : `Piano ${i}` })
  o.push({ k: 'pt', n: 0, j: 0, nome: 'Piano terra' })
  if (e.cantina) o.push({ k: 'cantina', n: -1, j: 0, nome: 'Cantina' })
  for (let j = 1; j <= e.sott; j++) o.push({ k: 'sott', n: -1 - j, j, nome: `Sotterraneo ${j}` })
  return o
}
function programma(e: Edificio, l: Livello): Stanze {
  const F = FUNZ[e.f]
  const r: Stanze = l.k === 'pt' ? F.pt : l.k === 'sup' ? (l.n === e.piani - 1 && e.piani > 2 ? [['Soffitta', 2], ['Ripostiglio', 1]] : F.sup)
    : l.k === 'cantina' ? F.cantina : l.j === 1 ? (F.sott ?? [['Cunicolo', 1], ['Stanza nascosta', 2], ['Cisterna', 1.5]]) : [['Galleria', 2], ['Antro', 3], ['Pozzo', 1], ['Stanza nascosta', 1.5]]
  const o: Stanze = []
  for (const [n, p] of r) { if (n === 'Camere') { const c = limita(Math.round(e.w * e.h / 18), 1, 8); for (let i = 1; i <= c; i++) o.push([`Camera ${i}`, 1]) } else o.push([n, p]) }
  return o.sort((a, b) => b[1] - a[1])
}
/** Tutti i tipi di stanza che il master può scegliere: quelli dei programmi delle funzioni. */
export const TIPI_STANZA = [...new Set(Object.values(FUNZ).flatMap((F) => [...F.pt, ...F.sup, ...F.cantina, ...(F.sott ?? [])].map(([n]) => n === 'Camere' ? 'Camera' : n)
  .concat(['Corridoio', 'Soffitta', 'Ripostiglio', 'Cunicolo', 'Stanza nascosta', 'Cisterna', 'Galleria', 'Antro', 'Pozzo', 'Tesoro', 'Cella'])).filter((n) => n !== '—'))].sort((a, b) => a.localeCompare(b))

// ---------- la pianta a celle (dal randomizzatore di ottobre) ----------
interface Rett { x: number; y: number; w: number; h: number }
interface Lato { x: number; y: number; asse: 'h' | 'v' }
const MIN = 3
function dividi(r: Rett, n: number, rnd: () => number): Rett[] {
  const foglie = [r]
  for (let k = 0; foglie.length < n && k < 200; k++) {
    foglie.sort((a, b) => b.w * b.h - a.w * a.h)
    const i = foglie.findIndex((f) => f.w >= 2 * MIN || f.h >= 2 * MIN); if (i < 0) break
    const f = foglie[i], lungo = f.w >= 2 * MIN && (f.w >= f.h || f.h < 2 * MIN) ? 'w' : 'h', L = lungo === 'w' ? f.w : f.h
    const taglio = Math.max(MIN, Math.min(L - MIN, Math.round(L * (.35 + rnd() * .3))))
    foglie.splice(i, 1, ...(lungo === 'w' ? [{ ...f, w: taglio }, { ...f, x: f.x + taglio, w: f.w - taglio }] : [{ ...f, h: taglio }, { ...f, y: f.y + taglio, h: f.h - taglio }]))
  }
  return foglie
}
const chiave = (l: Lato) => `${l.asse}${l.x},${l.y}`
const celleDi = (l: Lato): [[number, number], [number, number]] => l.asse === 'h' ? [[l.x, l.y - 1], [l.x, l.y]] : [[l.x - 1, l.y], [l.x, l.y]]
function latiMuro(zone: number[][], W: number, H: number): Lato[] {
  const z = (x: number, y: number) => x < 0 || y < 0 || x >= W || y >= H ? -1 : zone[y][x], o: Lato[] = []
  for (let y = 0; y <= H; y++) for (let x = 0; x < W; x++) if (z(x, y - 1) !== z(x, y)) o.push({ x, y, asse: 'h' })
  for (let y = 0; y < H; y++) for (let x = 0; x <= W; x++) if (z(x - 1, y) !== z(x, y)) o.push({ x, y, asse: 'v' })
  return o
}
function confini(zone: number[][], W: number, H: number) {
  const m = new Map<string, Lato[]>(), z = (x: number, y: number) => x < 0 || y < 0 || x >= W || y >= H ? -1 : zone[y][x]
  for (const l of latiMuro(zone, W, H)) { const [[ax, ay], [bx, by]] = celleDi(l), a = z(ax, ay), b = z(bx, by), k = a < b ? `${a}|${b}` : `${b}|${a}`; (m.get(k) ?? m.set(k, []).get(k)!).push(l) }
  return m
}
function latoPerPorta(l: Lato[], rnd: () => number): Lato {
  const per = new Map<string, Lato[]>()
  for (const x of l) { const k = x.asse === 'h' ? `h${x.y}` : `v${x.x}`; (per.get(k) ?? per.set(k, []).get(k)!).push(x) }
  const fila = [...per.values()].sort((a, b) => b.length - a.length)[0].sort((a, b) => a.x - b.x || a.y - b.y)
  const lontani = fila.length >= 3 ? fila.slice(1, -1) : fila
  return lontani[Math.floor(rnd() * lontani.length)]
}
/** Unisce i tratti di muro in spezzate, tenendo solo gli angoli. */
function spezzate(lati: Lato[]): PuntoM[][] {
  const k = (x: number, y: number) => `${x},${y}`, adiacenti = new Map<string, { id: number }[]>()
  const archi = lati.map((l, id) => { const a = k(l.x, l.y), b = l.asse === 'h' ? k(l.x + 1, l.y) : k(l.x, l.y + 1); for (const n of [a, b]) (adiacenti.get(n) ?? adiacenti.set(n, []).get(n)!).push({ id }); return { a, b } })
  const usato = new Set<number>(), out: string[][] = []
  const segui = (da: string, id: number) => {
    const punti = [da]; let ora = da, arco = id
    for (;;) {
      usato.add(arco); const e = archi[arco], poi = e.a === ora ? e.b : e.a; punti.push(poi); ora = poi
      const via = adiacenti.get(ora)!.filter((x) => !usato.has(x.id)); if (adiacenti.get(ora)!.length !== 2 || !via.length) break; arco = via[0].id
    }
    return punti
  }
  for (const [n, l] of adiacenti) if (l.length !== 2) for (const e of l) if (!usato.has(e.id)) out.push(segui(n, e.id))
  for (let id = 0; id < archi.length; id++) if (!usato.has(id)) out.push(segui(archi[id].a, id))
  return out.map((s) => {
    const p = s.map((q) => q.split(',').map(Number) as PuntoM), tieni: PuntoM[] = [p[0]]
    for (let i = 1; i < p.length - 1; i++) { const [a, b, c] = [p[i - 1], p[i], p[i + 1]]; if ((b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0]) !== 0) tieni.push(b) }
    tieni.push(p[p.length - 1]); return tieni
  })
}
const CON_CORRIDOIO = new Set(['locanda', 'villa', 'tempio', 'casa ricca', 'magazzino'])
const tratto = (l: Lato): [PuntoM, PuntoM] => l.asse === 'h' ? [[l.x, l.y], [l.x + 1, l.y]] : [[l.x, l.y], [l.x, l.y + 1]]

export function pianta(e: Edificio, nome?: string): PiantaBM {
  const L = livelli(e), l = L.find((x) => x.nome === nome) ?? L.find((x) => x.k === 'pt')!, ex = l.k === 'sott' && l.j > 1 ? 2 * (l.j - 1) : 0
  const W = Math.max(MIN, Math.round(e.w)) + 2 * ex, H = Math.max(MIN, Math.round(e.h)) + 2 * ex, cond = e.cond ?? 'comune'
  const rnd = rng(((e.semi?.[l.nome] ?? 1) * 7919 + hash(e.id + l.nome)) | 0)
  const zone = Array.from({ length: H }, () => new Array<number>(W).fill(-1))
  const prog = programma(e, l), rett: Rett[] = [], aperture: { l: Lato; tipo: AperturaBM['tipo'] }[] = []
  const nomi: string[] = [], corsie: PuntoM[] = []
  const nuova = (n: string, q: Rett) => { const i = rett.length; rett.push(q); nomi.push(n); for (let y = q.y; y < q.y + q.h; y++) for (let x = q.x; x < q.x + q.w; x++) zone[y][x] = i; return i }
  const sotterraneo = l.k === 'sott' && W * H >= 60
  if (!sotterraneo) {
    let parti: Rett[] = [{ x: 0, y: 0, w: W, h: H }], corridoio: Rett | null = null
    if (CON_CORRIDOIO.has(e.f) && l.k !== 'cantina' && Math.max(W, H) >= 12 && Math.min(W, H) >= 9) {
      const orizz = W >= H, lato = orizz ? H : W, off = Math.round(lato / 2 - 1 + (rnd() - .5) * 2)
      corridoio = orizz ? { x: 0, y: off, w: W, h: 2 } : { x: off, y: 0, w: 2, h: H }
      parti = orizz ? [{ x: 0, y: 0, w: W, h: off }, { x: 0, y: off + 2, w: W, h: H - off - 2 }] : [{ x: 0, y: 0, w: off, h: H }, { x: off + 2, y: 0, w: W - off - 2, h: H }]
    }
    const aree = parti.map((p) => p.w * p.h), tot = aree.reduce((t, a) => t + a, 0)
    const pezzi = parti.flatMap((p, i) => dividi(p, Math.max(1, Math.round(prog.length * aree[i] / tot)), rnd)).sort((a, b) => b.w * b.h - a.w * a.h)
    pezzi.forEach((q, i) => nuova(prog[Math.min(i, prog.length - 1)][0], q))
    const ic = corridoio ? nuova('Corridoio', corridoio) : -1
    // le porte: un albero dall'ingresso (corridoio o stanza più grande) che tocca tutte le stanze, più qualcuna in più
    const conf = confini(zone, W, H)
    const vicini = [...conf.entries()].map(([k, x]) => ({ a: +k.split('|')[0], b: +k.split('|')[1], l: x })).filter((c) => c.a >= 0)
    const dentro = new Set([ic >= 0 ? ic : 0]), usati = new Set<string>()
    const peso = (c: { a: number; b: number; l: Lato[] }) => (c.a === ic || c.b === ic ? 3 : 0) + Math.min(c.l.length, 4) * .2 + rnd() * 1.5
    while (dentro.size < rett.length) {
      const fuori = vicini.filter((c) => dentro.has(c.a) !== dentro.has(c.b)); if (!fuori.length) break
      fuori.sort((x, y) => peso(y) - peso(x)); const c = fuori[0]
      dentro.add(c.a); dentro.add(c.b); usati.add(`${c.a}|${c.b}`); aperture.push({ l: latoPerPorta(c.l, rnd), tipo: 'porta' })
    }
    for (const c of vicini) if (!usati.has(`${c.a}|${c.b}`) && c.l.length >= 3 && rnd() < .15) aperture.push({ l: latoPerPorta(c.l, rnd), tipo: 'porta' })
    if (l.k === 'pt' && e.f !== 'bancarella') {
      // l'ingresso dalla strada (lato in basso), dalla stanza d'ingresso o da quella più grande che tocca la strada
      const strada = (i: number) => (conf.get(`-1|${i}`) ?? []).filter((x) => x.asse === 'h' && x.y === H)
      const da = ic >= 0 && strada(ic).length ? ic : rett.map((_, i) => i).filter((i) => strada(i).length).sort((a, b) => rett[b].w * rett[b].h - rett[a].w * rett[a].h)[0]
      if (da !== undefined) aperture.push({ l: latoPerPorta(strada(da), rnd), tipo: 'ingresso' })
    }
    if (l.k !== 'cantina' && l.k !== 'sott') {
      const occupati = new Set(aperture.map((a) => chiave(a.l)))
      rett.forEach((_, i) => {
        const fin = e.stanze?.[`${l.nome}|${i}`]?.finestre ?? !SENZA_FINESTRE.test(nomi[i]); if (!fin) return
        ;(conf.get(`-1|${i}`) ?? []).forEach((x, n) => {
          const vicino = [-1, 0, 1].some((d) => occupati.has(chiave({ ...x, ...(x.asse === 'h' ? { x: x.x + d } : { y: x.y + d }) })))
          if (!vicino && n % 3 === 1) { aperture.push({ l: x, tipo: 'finestra' }); occupati.add(chiave(x)) }
        })
      })
    }
  } else {
    // un sotterraneo grande: stanze dentro le foglie, unite da corridoi a gomito (metà porte, metà varchi)
    const foglie = dividi({ x: 0, y: 0, w: W, h: H }, Math.max(prog.length, Math.round(W * H / 45)), rnd).sort((a, b) => b.w * b.h - a.w * a.h)
    foglie.forEach((f, i) => {
      const w = Math.max(MIN, Math.min(f.w - 1, Math.round(f.w * (.6 + rnd() * .3)))), h = Math.max(MIN, Math.min(f.h - 1, Math.round(f.h * (.6 + rnd() * .3))))
      nuova(prog[i % prog.length][0], { x: f.x + Math.floor(rnd() * Math.max(1, f.w - w)), y: f.y + Math.floor(rnd() * Math.max(1, f.h - h)), w: Math.min(w, f.w), h: Math.min(h, f.h) })
    })
    const ic = rett.length, varchi = new Set<string>(), c = (q: Rett): PuntoM => [q.x + Math.floor(q.w / 2), q.y + Math.floor(q.h / 2)]
    const collegate = [0]
    for (let i = 1; i < ic; i++) {
      const [x1, y1] = c(rett[i]); let j = 0, m = Infinity
      for (const k of collegate) { const [x, y] = c(rett[k]), d = Math.abs(x - x1) + Math.abs(y - y1); if (d < m) { m = d; j = k } }
      const [x0, y0] = c(rett[j]), pts: PuntoM[] = []; let x = x0, y = y0
      const verso = (tx: number, ty: number) => { while (x !== tx || y !== ty) { const nx = x + Math.sign(tx - x), ny = x === tx ? y + Math.sign(ty - y) : y; pts.push([x, y]); x = nx; y = ny } }
      if (rnd() < .5) { verso(x1, y0); verso(x1, y1) } else { verso(x0, y1); verso(x1, y1) }
      pts.push([x1, y1])
      for (const [px, py] of pts) if (zone[py]?.[px] === -1) { zone[py][px] = ic; corsie.push([px, py]) }
      for (let k = 1; k < pts.length; k++) { const [ax, ay] = pts[k - 1], [bx, by] = pts[k], a = zone[ay]?.[ax], b = zone[by]?.[bx]; if (a !== undefined && b !== undefined && a !== b) varchi.add(chiave(bx !== ax ? { x: Math.max(ax, bx), y: ay, asse: 'v' } : { x: ax, y: Math.max(ay, by), asse: 'h' })) }
      collegate.push(i)
    }
    if (corsie.length) { rett.push({ x: 0, y: 0, w: 0, h: 0 }); nomi.push('Corridoio') }
    for (const k of varchi) aperture.push({ l: { asse: k[0] as 'h' | 'v', x: +k.slice(1).split(',')[0], y: +k.split(',')[1] }, tipo: rnd() < .5 ? 'porta' : 'varco' })
  }
  // i diroccati: crolli nei muri e buchi nel pavimento
  const buchi: PuntoM[] = [], aperte = new Map(aperture.map((a) => [chiave(a.l), a]))
  let lati = latiMuro(zone, W, H)
  if (cond === 'diroccato') {
    for (const x of lati) if (!aperte.has(chiave(x)) && rnd() < .07) aperte.set(chiave(x), { l: x, tipo: 'varco' })
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) if (zone[y][x] >= 0 && rnd() < .03) buchi.push([x, y])
  }
  lati = lati.filter((x) => !aperte.has(chiave(x)))
  const ricco = cond === 'lussuoso' || e.ceto === 'ricco', sotto = l.k === 'sott' || l.k === 'cantina'
  const stanze: StanzaBM[] = rett.map((q, i) => {
    const o = e.stanze?.[`${l.nome}|${i}`] ?? {}, tipo = o.tipo ?? nomi[i]
    return { indice: i, tipo, nome: o.nome ?? tipo, pavimento: o.pavimento ?? (cond === 'povero' || cond === 'abbandonato' ? (sotto ? 'terra' : fondoDi(tipo, sotto, false) === 'nobile' ? 'legno' : fondoDi(tipo, sotto, false)) : fondoDi(tipo, sotto, ricco)),
      finestre: o.finestre ?? !SENZA_FINESTRE.test(nomi[i]), tua: !!e.stanze?.[`${l.nome}|${i}`], ...q, celle: nomi[i] === 'Corridoio' && sotterraneo ? corsie : [] }
  })
  const scala = L.length > 1 ? { x: ex + .5, y: ex + .5, w: 1.5, h: 3 } : null
  return {
    edificio: e.id, livello: l.nome, livelli: L.map((x) => x.nome), larghezza: W, profondita: H, impronta: ex ? { x: ex, y: ex, w: Math.round(e.w), h: Math.round(e.h) } : null,
    stanze, muri: spezzate(lati), aperture: [...aperte.values()].map((a) => { const [da, b] = tratto(a.l); return { tipo: a.tipo, da, a: b } }), buchi, scala, sotto,
    condizione: cond, condizioni: CONDIZIONI, tipiStanza: TIPI_STANZA, pavimenti: Object.entries(PAVIMENTI).map(([id, p]) => ({ id, ...p })),
    riassunto: `${l.nome} · ${W} × ${H} m · ${stanze.length} ${stanze.length === 1 ? 'stanza' : 'stanze'} · ${cond}${L.length > 1 ? ' · la scala resta nello stesso punto' : ''}`,
  }
}
function hash(s: string) { let h = 2166136261; for (let i = 0; i < s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 16777619); return h >>> 0 }
