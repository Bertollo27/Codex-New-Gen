// Le azioni dell'editor di zone delle BM unificate (distretto Mappe, cantiere Zona, passi F6-F7; demo approvata da
// Nico il 16/12/2026). Ogni azione che cambia il progetto risponde col progetto intero (ProgettoBM) e si può
// annullare. Il progetto sta nel banco sotto «zone-bm»; lo storico per Annulla resta in memoria finché la pagina vive.
import type { AcquaBM, EdificioBM, IsolaBM, MuroBM, PiantaBM, ProgettoBM, PuntoM, StradaBM, ZonaBM } from '../../../../condiviso/tipi.ts'
import { Errore, simula, type Banco } from '../catalogo.ts'
import { area, dentro, dist, curva, lerp } from './geometria.ts'
import { ACQUE, CETI, FUNZ, ISOLE, MACRO, MATERIALI, PORTE, PROFILI, RADICE, TETTI, TIPI, TORRI, VOCI } from './tabelle.ts'
import { cornE, edificiIsola, figli, imp, inizio, lineaAcqua, naturaGrezza, nuovoId, opere, profondita, radiceDi, rigeneraAttorno, rigeneraTutto, sgomberaIsola, zona, zonaIn, type Edificio, type Muro, type Stato, type Strada } from './genera.ts'
import { siToccano } from './geometria.ts'
import { CONDIZIONI, PAVIMENTI, TIPI_STANZA, livelli, pianta } from './pianta.ts'

const CHIAVE = 'zone-bm'
const stati = new WeakMap<Banco, Stato>(), storici = new WeakMap<Banco, string[]>()

async function carica(b: Banco): Promise<Stato> {
  let S = stati.get(b)
  if (!S) { S = (await b.leggi(CHIAVE) as Stato | null) ?? inizio(); stati.set(b, S) }
  return S
}
/** Un cambiamento: salva lo storico, applica, salva il progetto e risponde con la vista. */
async function cambia(b: Banco, fai: (S: Stato) => void): Promise<ProgettoBM> {
  const S = await carica(b), st = storici.get(b) ?? []
  const prima = JSON.stringify(S)
  fai(S)
  st.push(prima); if (st.length > 30) st.shift(); storici.set(b, st)
  await b.scrivi(CHIAVE, S)
  return vista(S, st.length)
}
const obj = (d: unknown) => (d && typeof d === 'object' ? d : {}) as Record<string, unknown>
const testo = (v: unknown, cosa: string) => { if (typeof v !== 'string' || !v.trim()) throw new Errore(`Manca ${cosa}`); return v.trim() }
function punti(v: unknown, min: number): PuntoM[] {
  if (!Array.isArray(v) || v.length < min || !v.every((p) => Array.isArray(p) && p.length === 2 && p.every((n) => typeof n === 'number' && isFinite(n)))) throw new Errore(`Servono almeno ${min} punti`)
  return (v as PuntoM[]).filter((p, i, a) => !i || dist(p, a[i - 1]) > 1.5).map(([x, y]) => [Math.round(x * 10) / 10, Math.round(y * 10) / 10])
}
const trovaZona = (S: Stato, id: unknown) => zona(S, String(id)) ?? (() => { throw new Errore('Zona sconosciuta') })()
const trovaEd = (S: Stato, id: unknown) => S.edifici.find((e) => e.id === id) ?? (() => { throw new Errore('Edificio sconosciuto') })()
const trovaStrada = (S: Stato, id: unknown) => S.strade.find((s) => s.id === id) ?? (() => { throw new Errore('Strada sconosciuta') })()
const trovaMuro = (S: Stato, id: unknown) => S.muri.find((m) => m.id === id) ?? (() => { throw new Errore('Muro sconosciuto') })()
const tuo = (e: Edificio) => { if (e.orig === 'auto') e.orig = 'tuo' }
const r1 = (v: number) => Math.round(v * 10) / 10
const pp = (pts: PuntoM[]): PuntoM[] => pts.map(([x, y]) => [r1(x), r1(y)])

// ---------- la vista che la pagina disegna ----------
function vista(S: Stato, annullabili: number): ProgettoBM {
  const zone: ZonaBM[] = S.zone.slice().sort((a, b) => profondita(S, a) - profondita(S, b)).map((z) => {
    const voci = Object.entries(VOCI).map(([voce, [nome, da, a]]) => { const i = imp(S, z, voce); return { voce, nome, valore: Number(i.v ?? .5), fonte: i.da, da, a } })
    const mie = Object.keys(VOCI).filter((k) => z.imp[k] != null)
    const profilo = !mie.length ? 'del tipo' : Object.entries(PROFILI).find(([, p]) => Object.keys(VOCI).every((k) => z.imp[k] === p[k]))?.[0] ?? 'su misura'
    const c = TIPI[z.tipo].ab ? imp(S, z, 'ceto') : null
    return {
      id: z.id, nome: z.nome, tipo: z.tipo, punti: z.punti, padre: z.padre, ceto: c ? String(c.v) : null, fonteCeto: c?.da ?? '', voci, profilo,
      edifici: S.edifici.filter((e) => e.zona === z.id).length, tuoi: S.edifici.filter((e) => e.zona === z.id && e.orig === 'tuo').length,
      strade: S.strade.filter((s) => s.zona === z.id).length, area: Math.round(area(z.punti)), trama: z.solchi ?? null,
    }
  })
  const linee = S.acque.map((a) => [a, lineaAcqua(a)] as const)
  const strade: StradaBM[] = S.strade.map((s) => {
    const ponti: PuntoM[][] = []; let tratto: PuntoM[] = []
    for (let i = 1; i < s.pts.length; i++) {
      const m: PuntoM = [(s.pts[i][0] + s.pts[i - 1][0]) / 2, (s.pts[i][1] + s.pts[i - 1][1]) / 2]
      const su = linee.some(([a, pts]) => ACQUE[a.tipo].area ? dentro(m, pts) : dLineaMin(m, pts) < a.larg / 2)
      if (su) { if (!tratto.length) tratto.push(s.pts[i - 1]); tratto.push(s.pts[i]) } else if (tratto.length) { ponti.push(pp(tratto)); tratto = [] }
    }
    if (tratto.length) ponti.push(pp(tratto))
    const maniglie = s.orig === 'atlante' || s.isola ? null : s.cp ?? s.pts.filter((_, i) => i % Math.max(2, Math.round(s.pts.length / 6)) === 0 || i === s.pts.length - 1)
    return { id: s.id, nome: s.nome ?? null, tipo: s.tipo, larghezza: s.larg, punti: pp(s.pts), maniglie: maniglie && pp(maniglie), origine: s.orig, zona: s.zona, isola: s.isola ?? null, ponti }
  })
  const acque: AcquaBM[] = linee.map(([a, pts]) => ({ id: a.id, nome: a.nome, tipo: a.tipo as AcquaBM['tipo'], area: ACQUE[a.tipo].area, punti: pp(pts), maniglie: a.cp, larghezza: a.larg, origine: a.orig }))
  const edifici: EdificioBM[] = S.edifici.map((e) => ({ id: e.id, funzione: e.f, x: r1(e.x), y: r1(e.y), angolo: Math.round(e.ang * 1000) / 1000, fronte: r1(e.w), profondita: r1(e.h), piani: e.piani, cantina: e.cantina, sotterranei: e.sott, tetto: e.tetto, ceto: e.ceto, condizione: e.cond ?? 'comune', origine: e.orig, zona: e.zona, isola: e.isola ?? null }))
  const muri: MuroBM[] = S.muri.map((m) => {
    const o = opere(S, m), M = MATERIALI[m.mat]
    return {
      id: m.id, nome: m.nome, materiale: m.mat, punti: pp(o.pts), maniglie: m.orig === 'auto' && m.zona ? zona(S, m.zona)!.punti : m.cp, chiuso: m.chiuso, spessore: M.spessore, altezza: M.altezza,
      torri: o.torri.map((t) => ({ x: r1(t.x), y: r1(t.y), r: t.r, tipo: m.torri })), porte: o.porte.map((p) => ({ x: r1(p.x), y: r1(p.y), angolo: p.a, larghezza: p.larg, tipo: p.tipo, strada: p.strada, origine: p.orig })),
      fossato: o.fossato && pp(o.fossato), tipoTorri: m.torri, passoTorri: m.passo, origine: m.orig, zona: m.zona,
    }
  })
  const isole: IsolaBM[] = ISOLE.flatMap((P): IsolaBM[] => {
    const posate = S.isole.filter((i) => i.p === P.id), base = { preset: P.id, nome: P.nome, quest: P.quest, larghezza: P.w, profondita: P.h, innesti: P.inn, nota: P.nota }
    return posate.length ? posate.map((i) => ({ ...base, id: i.id, x: r1(i.x), y: r1(i.y), angolo: i.ang, posata: true })) : [{ ...base, id: P.id, x: 0, y: 0, angolo: 0, posata: false }]
  })
  return {
    macro: MACRO, tipi: Object.entries(TIPI).map(([id, T]) => ({ id, nome: T.nome, colore: T.col, abitata: !!T.ab, natura: T.nat ?? null, sotto: T.sotto, funzioni: Object.keys(T.f ?? {}) })),
    funzioni: Object.entries(FUNZ).map(([id, F]) => ({ id, nome: F.nome })), tetti: Object.entries(TETTI).map(([id, colore]) => ({ id, colore })), ceti: CETI,
    profili: ['del tipo', ...Object.keys(PROFILI)], materiali: Object.entries(MATERIALI).map(([id, M]) => ({ id, nome: M.nome, colore: M.colore })), torri: Object.keys(TORRI), porte: PORTE,
    zone, acque, strade, edifici, natura: S.alberi.map((a) => ({ x: r1(a.x), y: r1(a.y), r: r1(a.r), tipo: a.k })), muri, isole,
    preset: [...S.preset.zone.map((p, i) => ({ id: `z${i}`, tipo: 'zona' as const, nome: p.nome, riassunto: TIPI[p.tipo].nome })),
      ...S.preset.edifici.map((p, i) => ({ id: `e${i}`, tipo: 'edificio' as const, nome: p.nome, riassunto: `${FUNZ[p.f].nome} · ${p.piani} piani${p.cantina ? ' + cantina' : ''}${p.sott ? ` + ${p.sott} sotterranei` : ''}` }))],
    annullabili,
  }
}
const dLineaMin = (p: PuntoM, pts: PuntoM[]) => { let m = 1e9; for (let i = 1; i < pts.length; i++) { const a = pts[i - 1], b = pts[i], dx = b[0] - a[0], dy = b[1] - a[1], l = dx * dx + dy * dy, t = Math.max(0, Math.min(1, l ? ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / l : 0)); m = Math.min(m, Math.hypot(a[0] + t * dx - p[0], a[1] + t * dy - p[1])) } return m }

// ---------- progetto ----------
simula({ nome: 'mappe.progetto.leggi', area: 'Mappe', descrizione: 'Il progetto della macrozona: zone, acque, strade, mura, edifici, natura, isole delle quest e preset.', esegui: async (b) => vista(await carica(b), storici.get(b)?.length ?? 0) })
simula({ nome: 'mappe.progetto.annulla', area: 'Mappe', descrizione: "Torna indietro di un cambiamento.", esegui: async (b) => {
  const st = storici.get(b) ?? []; const prima = st.pop(); if (!prima) throw new Errore('Niente da annullare')
  const S = JSON.parse(prima) as Stato; stati.set(b, S); await b.scrivi(CHIAVE, S); return vista(S, st.length)
} })
simula({ nome: 'mappe.progetto.rigenera', area: 'Mappe', descrizione: 'Rifà il proposto (🎲) di una zona o di tutto il progetto; le cose del master restano.', esegui: (b, d) => cambia(b, (S) => {
  const { zona: id } = obj(d)
  if (id) { const z = trovaZona(S, id); z.seme += 101; rigeneraAttorno(S, z) } else { for (const z of S.zone) z.seme += 101; rigeneraTutto(S) }
}) })
simula({ nome: 'mappe.progetto.natura', area: 'Mappe', descrizione: 'Rifà la natura grezza fuori dalle zone.', esegui: (b) => cambia(b, (S) => { naturaGrezza(S); rigeneraTutto(S) }) })
simula({ nome: 'mappe.progetto.ricomincia', area: 'Mappe', descrizione: 'Rimette il progetto di prova com\'era all\'inizio (si può annullare).', esegui: (b) => cambia(b, (S) => { Object.assign(S, inizio()) }) })

// ---------- zone ----------
function madre(S: Stato, pts: PuntoM[]) {
  let padre = null as ReturnType<typeof zona> | null, bd = -1
  for (const z of S.zone) if (pts.every((p) => dentro(p, z.punti))) { const d = profondita(S, z); if (d > bd) { bd = d; padre = z } }
  const tipi = padre ? TIPI[padre.tipo].sotto : RADICE
  return padre && tipi.length ? { padre, tipi } : { padre: null, tipi: RADICE, senza: padre?.nome }
}
simula({ nome: 'mappe.zona.tipi', area: 'Mappe', descrizione: 'Per un contorno disegnato: in quale zona cade e che tipi può avere.', esegui: async (b, d) => {
  const S = await carica(b), m = madre(S, punti(obj(d).punti, 3))
  return { padre: m.padre?.id ?? null, nomePadre: m.padre?.nome ?? null, senzaSotto: m.senza ?? null, tipi: m.tipi }
} })
simula({ nome: 'mappe.zona.crea', area: 'Mappe', descrizione: 'Crea una zona del tipo scelto (dentro un\'altra diventa sotto-zona) e la riempie.', esegui: (b, d) => cambia(b, (S) => {
  const o = obj(d), pts = punti(o.punti, 3), t = testo(o.tipo, 'il tipo'), m = madre(S, pts)
  if (!TIPI[t] || !m.tipi.includes(t)) throw new Errore('Tipo di zona non ammesso qui')
  const nomi: Record<string, string> = {}, n = S.zone.filter((z) => z.tipo === t).length
  const z = { id: nuovoId(S, 'z'), tipo: t, nome: (nomi[t] ?? TIPI[t].nome) + (n ? ` ${n + 1}` : ''), punti: pts, padre: m.padre?.id ?? null, seme: S.seq * 7919, imp: {} }
  S.zone.push(z); S.alberi = S.alberi.filter((a) => a.zona || !dentro([a.x, a.y], pts)); rigeneraAttorno(S, z)
}) })
simula({ nome: 'mappe.zona.modifica', area: 'Mappe', descrizione: 'Cambia nome, tipo, contorno, ceto, profilo o una voce (valore null = torna a quella ereditata).', esegui: (b, d) => cambia(b, (S) => {
  const o = obj(d), z = trovaZona(S, o.id)
  if (o.nome !== undefined) z.nome = testo(o.nome, 'il nome')
  if (o.punti !== undefined) z.punti = punti(o.punti, 3)
  if (o.tipo !== undefined) { const t = String(o.tipo); if (!TIPI[t]) throw new Errore('Tipo sconosciuto'); z.tipo = t; z.imp = {}; for (const f of figli(S, z.id)) if (!TIPI[t].sotto.includes(f.tipo)) f.padre = z.padre }
  if (o.ceto !== undefined) { if (o.ceto === null) delete z.imp.ceto; else if (CETI.includes(String(o.ceto))) z.imp.ceto = String(o.ceto); else throw new Errore('Ceto sconosciuto') }
  if (o.profilo !== undefined) { if (o.profilo === 'del tipo') for (const k in VOCI) delete z.imp[k]; else if (PROFILI[String(o.profilo)]) Object.assign(z.imp, PROFILI[String(o.profilo)]); else throw new Errore('Profilo sconosciuto') }
  if (o.voce !== undefined) { const k = String(o.voce); if (!VOCI[k]) throw new Errore('Voce sconosciuta'); if (o.valore === null) delete z.imp[k]; else z.imp[k] = Math.max(0, Math.min(1, Number(o.valore))) }
  rigeneraAttorno(S, z)
}) })
simula({ nome: 'mappe.zona.mani', area: 'Mappe', descrizione: 'Ridà al generatore gli edifici che il master aveva fatto suoi in una zona.', esegui: (b, d) => cambia(b, (S) => {
  const z = trovaZona(S, obj(d).id); for (const e of S.edifici) if (e.zona === z.id && e.orig === 'tuo') e.orig = 'auto'; rigeneraAttorno(S, z)
}) })
simula({ nome: 'mappe.zona.togli', area: 'Mappe', descrizione: 'Toglie una zona: le sue sotto-zone salgono di un livello.', esegui: (b, d) => cambia(b, (S) => {
  const z = trovaZona(S, obj(d).id)
  for (const f of figli(S, z.id)) f.padre = z.padre
  S.zone = S.zone.filter((x) => x !== z); S.edifici = S.edifici.filter((e) => e.zona !== z.id); S.strade = S.strade.filter((s) => s.zona !== z.id); S.alberi = S.alberi.filter((a) => a.zona !== z.id)
  for (const m of S.muri) if (m.zona === z.id) { if (m.orig === 'auto') { m.cp = z.punti; m.orig = 'tuo' } m.zona = null }
  const p = zona(S, z.padre); if (p) rigeneraAttorno(S, p); else { naturaGrezza(S); rigeneraTutto(S) }
}) })

// ---------- strade ----------
simula({ nome: 'mappe.strada.disegna', area: 'Mappe', descrizione: 'Una strada del master: le case si rimettono lungo di lei.', esegui: (b, d) => cambia(b, (S) => {
  const pts = punti(obj(d).punti, 2), z = zonaIn(S, pts[Math.floor(pts.length / 2)])
  const s: Strada = { id: nuovoId(S, 's'), cp: pts, pts: curva(pts, 3), larg: 5, tipo: 'via', orig: 'tuo', zona: z?.id ?? null }
  S.strade.push(s); S.edifici = S.edifici.filter((e) => e.orig !== 'auto' || !s.pts.some((p) => dentro(p, cornE(e, 2.5))))
  if (z) rigeneraAttorno(S, z); else rigeneraTutto(S)
}) })
simula({ nome: 'mappe.strada.modifica', area: 'Mappe', descrizione: 'Sposta le maniglie di una strada (diventa del master) o ne cambia il tipo.', esegui: (b, d) => cambia(b, (S) => {
  const o = obj(d), s = trovaStrada(S, o.id)
  if (s.orig === 'atlante') throw new Errore(`${s.nome}: viene dall'Atlante, si cambia lì`)
  if (s.isola) throw new Errore('Il raccordo segue la sua isola')
  if (o.maniglie !== undefined) { s.cp = punti(o.maniglie, 2); s.pts = curva(s.cp, 3) }
  if (o.tipo !== undefined) { const t = String(o.tipo) as Strada['tipo']; if (!['via', 'vicolo', 'sentiero'].includes(t)) throw new Errore('Tipo di strada non ammesso'); s.tipo = t; s.larg = t === 'via' ? 5 : 3 }
  s.orig = 'tuo'; const z = zona(S, s.zona) ?? zonaIn(S, s.pts[Math.floor(s.pts.length / 2)]); if (z) { s.zona = z.id; rigeneraAttorno(S, z) } else rigeneraTutto(S)
}) })
simula({ nome: 'mappe.strada.togli', area: 'Mappe', descrizione: 'Toglie una strada (non quelle dell\'Atlante né i raccordi delle isole).', esegui: (b, d) => cambia(b, (S) => {
  const s = trovaStrada(S, obj(d).id)
  if (s.orig === 'atlante') throw new Errore(`${s.nome}: viene dall'Atlante, si cambia lì`)
  if (s.isola) throw new Errore('Il raccordo segue la sua isola')
  S.strade = S.strade.filter((x) => x !== s); const z = zona(S, s.zona); if (z) rigeneraAttorno(S, z); else rigeneraTutto(S)
}) })

// ---------- acque (dipingibili: fiume, ruscello, canale come linee; lago e stagno come aree) ----------
simula({ nome: 'mappe.acqua.disegna', area: 'Mappe', descrizione: 'Dipinge un\'acqua: fiume, ruscello o canale lungo i punti, lago o stagno dentro il contorno.', esegui: (b, d) => cambia(b, (S) => {
  const o = obj(d), t = testo(o.tipo, 'il tipo d\'acqua'), A = ACQUE[t]; if (!A) throw new Errore('Tipo d\'acqua sconosciuto')
  const n = S.acque.filter((a) => a.tipo === t).length
  S.acque.push({ id: nuovoId(S, 'a'), nome: A.nome + (n ? ` ${n + 1}` : ''), tipo: t, cp: punti(o.punti, A.area ? 3 : 2), larg: A.larghezza, orig: 'tuo' })
  rigeneraTutto(S)
}) })
simula({ nome: 'mappe.acqua.modifica', area: 'Mappe', descrizione: 'Cambia maniglie, larghezza, tipo o nome di un\'acqua (anche il fiume dell\'Atlante: diventa del master).', esegui: (b, d) => cambia(b, (S) => {
  const o = obj(d), a = S.acque.find((x) => x.id === o.id); if (!a) throw new Errore('Acqua sconosciuta')
  if (o.nome !== undefined) a.nome = testo(o.nome, 'il nome')
  if (o.tipo !== undefined) { const t = String(o.tipo); if (!ACQUE[t] || ACQUE[t].area !== ACQUE[a.tipo].area) throw new Errore('Un\'acqua a linea resta a linea, un\'area resta area'); a.tipo = t; if (!ACQUE[t].area) a.larg = ACQUE[t].larghezza }
  if (o.larghezza !== undefined) a.larg = Math.max(1, Math.min(60, Number(o.larghezza)))
  if (o.maniglie !== undefined) a.cp = punti(o.maniglie, ACQUE[a.tipo].area ? 3 : 2)
  a.orig = 'tuo'; rigeneraTutto(S)
}) })
simula({ nome: 'mappe.acqua.togli', area: 'Mappe', descrizione: 'Toglie un\'acqua.', esegui: (b, d) => cambia(b, (S) => {
  const id = obj(d).id; if (!S.acque.some((a) => a.id === id)) throw new Errore('Acqua sconosciuta'); S.acque = S.acque.filter((a) => a.id !== id); naturaGrezza(S); rigeneraTutto(S)
}) })

// ---------- mura, torri e porte (Nico 16/12) ----------
const nuovoMuro = (S: Stato, nome: string, mat: string, cp: PuntoM[], chiuso: boolean, zona: string | null, orig: Muro['orig']): Muro =>
  ({ id: nuovoId(S, 'm'), nome, mat, cp, chiuso, torri: mat === 'palizzata' || mat === 'secco' ? 'torrette' : mat === 'terrapieno' ? 'bastioni' : 'tonde', passo: mat === 'secco' ? 60 : 40, fossato: mat === 'terrapieno', orig, zona, porte: [], tipiPorte: {} })
simula({ nome: 'mappe.muro.cingi', area: 'Mappe', descrizione: 'Cinge una zona di mura che ne seguono il contorno; porte dove passano le strade che escono.', esegui: (b, d) => cambia(b, (S) => {
  const o = obj(d), z = trovaZona(S, o.zona), mat = String(o.materiale ?? 'pietra'); if (!MATERIALI[mat]) throw new Errore('Materiale sconosciuto')
  if (S.muri.some((m) => m.zona === z.id)) throw new Errore(`${z.nome} ha già le sue mura`)
  S.muri.push(nuovoMuro(S, `Mura di ${z.nome}`, mat, [], true, z.id, 'auto')); rigeneraAttorno(S, z)
}) })
simula({ nome: 'mappe.muro.disegna', area: 'Mappe', descrizione: 'Un muro del master lungo i punti, aperto o chiuso.', esegui: (b, d) => cambia(b, (S) => {
  const o = obj(d), chiuso = !!o.chiuso, pts = punti(o.punti, chiuso ? 3 : 2), mat = String(o.materiale ?? 'pietra'); if (!MATERIALI[mat]) throw new Errore('Materiale sconosciuto')
  S.muri.push(nuovoMuro(S, `${MATERIALI[mat].nome} ${S.muri.length + 1}`, mat, pts, chiuso, zonaIn(S, pts[0])?.id ?? null, 'tuo')); rigeneraTutto(S)
}) })
simula({ nome: 'mappe.muro.modifica', area: 'Mappe', descrizione: 'Cambia materiale, torri, passo delle torri, fossato, nome, maniglie o il tipo di una porta.', esegui: (b, d) => cambia(b, (S) => {
  const o = obj(d), m = trovaMuro(S, o.id)
  if (o.nome !== undefined) m.nome = testo(o.nome, 'il nome')
  if (o.materiale !== undefined) { if (!MATERIALI[String(o.materiale)]) throw new Errore('Materiale sconosciuto'); m.mat = String(o.materiale) }
  if (o.torri !== undefined) { if (TORRI[String(o.torri)] === undefined) throw new Errore('Tipo di torre sconosciuto'); m.torri = String(o.torri) }
  if (o.passo !== undefined) m.passo = Math.max(12, Math.min(120, Number(o.passo)))
  if (o.fossato !== undefined) m.fossato = !!o.fossato
  if (o.chiuso !== undefined) m.chiuso = !!o.chiuso
  if (o.maniglie !== undefined) { m.cp = punti(o.maniglie, m.chiuso ? 3 : 2); m.orig = 'tuo' }
  if (o.porta !== undefined) { // porta: { strada, tipo } per una porta automatica, { indice, tipo } per una del master
    const p = obj(o.porta), t = String(p.tipo); if (!PORTE.includes(t)) throw new Errore('Tipo di porta sconosciuto')
    if (p.strada) m.tipiPorte[String(p.strada)] = t; else { const q = m.porte[Number(p.indice)]; if (!q) throw new Errore('Porta sconosciuta'); q.tipo = t }
  }
  rigeneraTutto(S)
}) })
simula({ nome: 'mappe.muro.porta', area: 'Mappe', descrizione: 'Apre una porta del master nel muro, nel punto più vicino; con «togli» toglie quella vicina.', esegui: (b, d) => cambia(b, (S) => {
  const o = obj(d), m = trovaMuro(S, o.muro), p = punti([o.punto], 1)[0]
  if (o.togli) { const i = m.porte.findIndex((q) => dist([q.x, q.y], p) < 8); if (i < 0) throw new Errore('Qui non c\'è una porta del master'); m.porte.splice(i, 1) }
  else { const t = String(o.tipo ?? 'porta'); if (!PORTE.includes(t)) throw new Errore('Tipo di porta sconosciuto'); m.porte.push({ x: p[0], y: p[1], tipo: t }) }
  rigeneraTutto(S)
}) })
simula({ nome: 'mappe.muro.togli', area: 'Mappe', descrizione: 'Toglie un muro con le sue torri e porte.', esegui: (b, d) => cambia(b, (S) => { const m = trovaMuro(S, obj(d).id); S.muri = S.muri.filter((x) => x !== m); rigeneraTutto(S) }) })

// ---------- edifici ----------
simula({ nome: 'mappe.edificio.modifica', area: 'Mappe', descrizione: 'Cambia funzione, ceto, tetto, misure, piani, cantina, sotterranei o posizione di un edificio (diventa del master).', esegui: (b, d) => cambia(b, (S) => {
  const o = obj(d), e = trovaEd(S, o.id)
  if (e.isola) throw new Errore("La pianta di un'isola si decide nel Luogo della quest")
  if (o.funzione !== undefined) { const f = String(o.funzione); if (!FUNZ[f]) throw new Errore('Funzione sconosciuta'); e.f = f; e.tetto = FUNZ[f].tetto; if (f === 'tempio' && !e.sott) e.sott = 1 }
  if (o.ceto !== undefined) { if (!CETI.includes(String(o.ceto))) throw new Errore('Ceto sconosciuto'); e.ceto = String(o.ceto) }
  if (o.tetto !== undefined) { if (!TETTI[String(o.tetto)]) throw new Errore('Tetto sconosciuto'); e.tetto = String(o.tetto) }
  if (o.fronte !== undefined) e.w = Math.max(3, Math.min(24, Number(o.fronte)))
  if (o.profondita !== undefined) e.h = Math.max(2, Math.min(24, Number(o.profondita)))
  if (o.piani !== undefined) e.piani = Math.max(1, Math.min(6, Math.round(Number(o.piani))))
  if (o.cantina !== undefined) e.cantina = !!o.cantina
  if (o.sotterranei !== undefined) e.sott = Math.max(0, Math.min(3, Math.round(Number(o.sotterranei))))
  if (o.angolo !== undefined) e.ang = Number(o.angolo)
  if (o.condizione !== undefined) { if (!CONDIZIONI.includes(String(o.condizione))) throw new Errore('Condizione sconosciuta'); e.cond = String(o.condizione) }
  tuo(e)
  if (o.x !== undefined || o.y !== undefined || o.angolo !== undefined) {
    e.x = Number(o.x ?? e.x); e.y = Number(o.y ?? e.y); const z = zonaIn(S, [e.x, e.y]); e.zona = z?.id ?? null
    S.edifici = S.edifici.filter((x) => x === e || x.orig !== 'auto' || !siToccano(cornE(e, .3), cornE(x)))
    if (z) rigeneraAttorno(S, z)
  }
}) })
simula({ nome: 'mappe.edificio.torna', area: 'Mappe', descrizione: 'Ridà un edificio al generatore (torna al proposto).', esegui: (b, d) => cambia(b, (S) => {
  const e = trovaEd(S, obj(d).id); if (e.isola) throw new Errore("Fa parte di un'isola di quest"); e.orig = 'auto'; const z = zona(S, e.zona); if (z) rigeneraAttorno(S, z)
}) })
simula({ nome: 'mappe.edificio.togli', area: 'Mappe', descrizione: 'Toglie un edificio (se è di un\'isola, toglie l\'isola).', esegui: (b, d) => cambia(b, (S) => {
  const e = trovaEd(S, obj(d).id)
  if (e.isola) togliIsola(S, e.isola); else S.edifici = S.edifici.filter((x) => x !== e)
}) })
simula({ nome: 'mappe.edificio.pianta', area: 'Mappe', descrizione: 'La piantina di un livello dell\'edificio (dall\'alto in basso, scala fissa).', esegui: async (b, d): Promise<PiantaBM> => {
  const S = await carica(b), o = obj(d); return pianta(trovaEd(S, o.id), o.livello ? String(o.livello) : undefined)
} })

// ---------- la pianta di ogni livello: rifarla a caso e personalizzare le stanze (randomizzatore di ottobre) ----------
const livelloDi = (e: Edificio, l: unknown) => { const n = String(l ?? 'Piano terra'); if (!livelli(e).some((x) => x.nome === n)) throw new Errore('Livello sconosciuto'); return n }
simula({ nome: 'mappe.pianta.rifai', area: 'Mappe', descrizione: 'Rifà a caso la pianta di un livello (🎲): stanze, porte e finestre nuove; le stanze ritoccate tornano proposte.', esegui: async (b, d) => {
  await cambia(b, (S) => {
    const o = obj(d), e = trovaEd(S, o.id); if (e.isola) throw new Errore("La pianta di un'isola si decide nel Luogo della quest")
    const n = livelloDi(e, o.livello); e.semi = { ...e.semi, [n]: (e.semi?.[n] ?? 1) + 1 }
    if (e.stanze) for (const k of Object.keys(e.stanze)) if (k.startsWith(n + '|')) delete e.stanze[k]
    tuo(e)
  })
  const S = await carica(b), o = obj(d); return pianta(trovaEd(S, o.id), livelloDi(trovaEd(S, o.id), o.livello))
} })
simula({ nome: 'mappe.stanza.modifica', area: 'Mappe', descrizione: 'Personalizza una stanza della pianta: tipo, nome, pavimento, finestre; «torna» la ridà al generatore.', esegui: async (b, d) => {
  await cambia(b, (S) => {
    const o = obj(d), e = trovaEd(S, o.id); if (e.isola) throw new Errore("La pianta di un'isola si decide nel Luogo della quest")
    const n = livelloDi(e, o.livello), i = Number(o.stanza); if (!Number.isInteger(i) || i < 0 || i >= pianta(e, n).stanze.length) throw new Errore('Stanza sconosciuta')
    const k = `${n}|${i}`, st = { ...(e.stanze?.[k] ?? {}) }
    if (o.torna) { const tutte = { ...e.stanze }; delete tutte[k]; e.stanze = tutte; return }
    if (o.tipo !== undefined) { const t = String(o.tipo); if (!TIPI_STANZA.includes(t)) throw new Errore('Tipo di stanza sconosciuto'); st.tipo = t; delete st.nome }
    if (o.nome !== undefined) st.nome = testo(o.nome, 'il nome')
    if (o.pavimento !== undefined) { if (!PAVIMENTI[String(o.pavimento)]) throw new Errore('Pavimento sconosciuto'); st.pavimento = String(o.pavimento) }
    if (o.finestre !== undefined) st.finestre = !!o.finestre
    e.stanze = { ...e.stanze, [k]: st }; tuo(e)
  })
  const S = await carica(b), o = obj(d); return pianta(trovaEd(S, o.id), livelloDi(trovaEd(S, o.id), o.livello))
} })

// ---------- isole delle quest ----------
function togliIsola(S: Stato, id: string) { S.isole = S.isole.filter((i) => i.id !== id); S.edifici = S.edifici.filter((e) => e.isola !== id); rigeneraTutto(S) }
const coordinate = (o: Record<string, unknown>) => { const [p] = punti([[Number(o.x), Number(o.y)]], 1); return { x: p[0], y: p[1], ang: Number(o.angolo ?? 0) || 0 } }
simula({ nome: 'mappe.isola.posa', area: 'Mappe', descrizione: "Posa l'isola di una quest: i raccordi la collegano alle strade e il quartiere attorno si rifà.", esegui: (b, d) => cambia(b, (S) => {
  const o = obj(d), P = ISOLE.find((p) => p.id === o.preset); if (!P) throw new Errore('Isola sconosciuta')
  const is = { id: nuovoId(S, 'i'), p: P.id, ...coordinate(o) }
  sgomberaIsola(S, is); S.isole.push(is); edificiIsola(S, is); rigeneraTutto(S)
}) })
simula({ nome: 'mappe.isola.sposta', area: 'Mappe', descrizione: "Sposta o gira un'isola posata.", esegui: (b, d) => cambia(b, (S) => {
  const o = obj(d), is = S.isole.find((i) => i.id === o.id); if (!is) throw new Errore('Isola sconosciuta')
  Object.assign(is, coordinate({ x: is.x, y: is.y, angolo: is.ang, ...o })); edificiIsola(S, is); sgomberaIsola(S, is); rigeneraTutto(S)
}) })
simula({ nome: 'mappe.isola.togli', area: 'Mappe', descrizione: "Toglie un'isola dal progetto (resta nella scheda Quest).", esegui: (b, d) => cambia(b, (S) => {
  const id = String(obj(d).id); if (!S.isole.some((i) => i.id === id)) throw new Errore('Isola sconosciuta'); togliIsola(S, id)
}) })

// ---------- preset ----------
simula({ nome: 'mappe.preset.salva', area: 'Mappe', descrizione: 'Salva una zona (tipo e impostazioni) o un edificio come preset.', esegui: (b, d) => cambia(b, (S) => {
  const o = obj(d)
  if (o.zona) { const z = trovaZona(S, o.zona); S.preset.zone.push({ nome: `${z.nome} (preset)`, tipo: z.tipo, imp: { ...z.imp } }) }
  else { const e = trovaEd(S, o.edificio); S.preset.edifici.push({ nome: `${FUNZ[e.f].nome} ${e.piani} piani (preset)`, f: e.f, w: e.w, h: e.h, piani: e.piani, cantina: e.cantina, sott: e.sott, tetto: e.tetto, ceto: e.ceto }) }
}) })
simula({ nome: 'mappe.preset.applica', area: 'Mappe', descrizione: 'Applica un preset alla zona o all\'edificio scelto.', esegui: (b, d) => cambia(b, (S) => {
  const o = obj(d), id = String(o.preset), i = Number(id.slice(1))
  if (id[0] === 'z') { const p = S.preset.zone[i], z = trovaZona(S, o.zona); if (!p) throw new Errore('Preset sconosciuto'); z.tipo = p.tipo; z.imp = { ...p.imp }; rigeneraAttorno(S, z) }
  else { const p = S.preset.edifici[i], e = trovaEd(S, o.edificio); if (!p) throw new Errore('Preset sconosciuto'); if (e.isola) throw new Errore("La pianta di un'isola si decide nel Luogo"); Object.assign(e, { f: p.f, w: p.w, h: p.h, piani: p.piani, cantina: p.cantina, sott: p.sott, tetto: p.tetto, ceto: p.ceto }); tuo(e) }
}) })

void radiceDi; void lerp
