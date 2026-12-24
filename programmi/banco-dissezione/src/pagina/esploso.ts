// LO SPEZZATO DEI PEZZI (Nico 24/12 14:47: «la sagoma del modello in mezza trasparenza in centro, i pezzi discosti
// intorno al modello in modo che non si sovrappongano; selezionando un pezzo si spegne il suo spezzato e si accende sul
// modello»). La sagoma è il modello intero, grigio e trasparente; ogni pezzo spento sta in una casella accanto, a
// grandezza vera; quello acceso torna al suo posto dentro la sagoma, con la sua texture. Un gruppo salvato ha una
// casella sola e si sposta tutto insieme. Solo disegno e puntamento: le maglie condividono gli attributi del modello.
import * as THREE from 'three'
import type { Colpo, Vista3d } from './vista3d.ts'

type Xyz = [number, number, number]
export interface PezzoEsploso { id: string; f: Uint8Array; n?: number }
/** Un'unità da disporre: un pezzo libero o un gruppo, col suo ingombro. */
export interface Ingombro { chiave: string; min: Xyz; max: Xyz }
interface Parte { me: THREE.Mesh; tri: Uint32Array; base: THREE.Matrix4; da: THREE.Mesh }
interface Pezzo { id: string; parti: Parte[]; ora: THREE.Vector3; meta: THREE.Vector3; min: Xyz; max: Xyz }

/**
 * Le caselle attorno alla sagoma: ogni unità va dal lato dove sta sul modello (quelle in mezzo dal lato più leggero),
 * in colonne che partono dal bordo della sagoma e vanno verso fuori. In una colonna le unità scendono in ordine
 * d'altezza e ognuna resta il più possibile all'altezza vera; quando una colonna è piena se ne apre un'altra. Nessuna
 * casella tocca un'altra né la sagoma (vista di fronte, piano x-y); tutte stanno alla profondità del centro del modello.
 * Le colonne si allungano sopra e sotto la sagoma quanto serve perché il tutto abbia la forma della vista (aspetto =
 * larghezza / altezza): con tanti pezzi non diventa una striscia sottile. Dà lo spostamento di ogni unità.
 */
export function disponi (modello: { min: Xyz; max: Xyz }, unita: Ingombro[], aspetto = 1.4): Map<string, Xyz> {
  let meglio: Map<string, Xyz> | null = null, scarto = Infinity
  for (const k of [1, 1.3, 1.7, 2.2, 3, 4, 5.5]) {
    const { caselle, w, h } = colonne(modello, unita, k), d = Math.abs(Math.log((w / h) / aspetto))
    if (d < scarto - 1e-9) { scarto = d; meglio = caselle }
  }
  return meglio ?? new Map()
}

/** Una disposizione con le colonne alte k volte la sagoma: le caselle e la grandezza del tutto. */
function colonne (modello: { min: Xyz; max: Xyz }, unita: Ingombro[], k: number): { caselle: Map<string, Xyz>; w: number; h: number } {
  const [x0, y0, z0] = modello.min, [x1, y1, z1] = modello.max, H = Math.max(y1 - y0, 1e-6), W = x1 - x0
  const cx = (x0 + x1) / 2, cz = (z0 + z1) / 2, spazio = H * 0.035, extra = H * (k - 1) / 2, sopra = y1 + H * 0.04 + extra, sotto = y0 - H * 0.04 - extra
  const lati: [Ingombro[], Ingombro[]] = [[], []], mezzo: Ingombro[] = [], peso = [0, 0]
  const area = (u: Ingombro) => (u.max[0] - u.min[0] + spazio) * (u.max[1] - u.min[1] + spazio)
  for (const u of unita) {
    const bx = (u.min[0] + u.max[0]) / 2
    if (Math.abs(bx - cx) < W * 0.08) mezzo.push(u); else { const l = bx > cx ? 1 : 0; lati[l].push(u); peso[l] += area(u) }
  }
  for (const u of mezzo.sort((a, b) => area(b) - area(a))) { const l = peso[1] <= peso[0] ? 1 : 0; lati[l].push(u); peso[l] += area(u) }
  const fuori = new Map<string, Xyz>()
  lati.forEach((lista, l) => {
    const verso = l ? 1 : -1
    let bordo = l ? x1 + spazio * 1.5 : x0 - spazio * 1.5, colonna: { u: Ingombro; cima: number }[] = [], cursore = sopra
    const chiudi = () => {
      if (!colonna.length) return
      const largo = Math.max(...colonna.map((c) => c.u.max[0] - c.u.min[0])), centro = bordo + verso * largo / 2
      for (const { u, cima } of colonna) fuori.set(u.chiave, [centro - (u.min[0] + u.max[0]) / 2, cima - u.max[1], cz - (u.min[2] + u.max[2]) / 2])
      bordo += verso * (largo + spazio); colonna = []; cursore = sopra
    }
    for (const u of lista.sort((a, b) => b.max[1] - a.max[1] || a.chiave.localeCompare(b.chiave))) {
      const alto = u.max[1] - u.min[1]
      let cima = Math.min(u.max[1], cursore)
      if (cima - alto < sotto && colonna.length) { chiudi(); cima = Math.min(u.max[1], cursore) }
      if (cima - alto < sotto) cima = Math.min(cursore, sotto + alto)   // più giù non si può: sale quanto serve
      colonna.push({ u, cima }); cursore = cima - alto - spazio * 0.6
    }
    chiudi()
  })
  let a = x0, b = x1, c = y0, d = y1
  for (const u of unita) { const s = fuori.get(u.chiave)!; a = Math.min(a, u.min[0] + s[0]); b = Math.max(b, u.max[0] + s[0]); c = Math.min(c, u.min[1] + s[1]); d = Math.max(d, u.max[1] + s[1]) }
  return { caselle: fuori, w: b - a, h: d - c }
}

export class Esploso {
  private v: Vista3d
  private g = new THREE.Group()
  private sagoma = new THREE.Group()
  private pezzi = new Map<string, Pezzo>()
  /** il pezzo di ogni triangolo (-1 = nessuno), per sapere cosa c'è sotto la sagoma */
  private diTri = new Int32Array(0)
  private ordine: string[] = []
  private firma = ''
  private firmaCaselle = ''
  private caselle = new Map<string, Xyz>()
  private unitaDi = new Map<string, string>()
  private acceso = false
  private animazione = 0
  private sopra: string | null = null
  private evidenza = new Map<THREE.Material, THREE.Material>()
  private matSagoma = new THREE.MeshBasicMaterial({ color: 0xc4cad4, transparent: true, opacity: 0.3, depthWrite: false, polygonOffset: true, polygonOffsetFactor: 2, polygonOffsetUnits: 2 })
  private matProfondita = new THREE.MeshBasicMaterial({ colorWrite: false, polygonOffset: true, polygonOffsetFactor: 2, polygonOffsetUnits: 2 })

  constructor (v: Vista3d) { this.v = v; this.g.visible = false; this.g.add(this.sagoma); v.scena.add(this.g) }

  get attivo () { return this.acceso }

  /**
   * I pezzi (con l'unità di ognuno: il gruppo salvato, o il pezzo stesso) e quelli accesi, che stanno al loro posto.
   * Le maglie si rifanno solo se cambiano i pezzi, le caselle solo se cambiano le unità; altrimenti si spostano soltanto.
   */
  mostra (pezzi: PezzoEsploso[], unitaDi: Map<string, string>, accesi: Set<string>) {
    const firma = pezzi.map((p) => `${p.id}:${p.n ?? ''}`).join('|') + `#${this.v.maglie.length}:${this.v.triangoli.length}`
    if (firma !== this.firma) { this.costruisci(pezzi); this.firma = firma; this.firmaCaselle = '' }
    this.unitaDi = new Map(pezzi.map((p) => [p.id, unitaDi.get(p.id) ?? p.id]))
    const firmaCaselle = this.ordine.map((id) => `${id}>${this.unitaDi.get(id)}`).join('|')
    if (firmaCaselle !== this.firmaCaselle) { const t = (this.v as { tela?: HTMLCanvasElement }).tela, aspetto = t?.clientWidth && t.clientHeight ? t.clientWidth / t.clientHeight : 1.4
      this.caselle = disponi({ min: this.v.box.min.toArray() as Xyz, max: this.v.box.max.toArray() as Xyz }, this.ingombri(), aspetto); this.firmaCaselle = firmaCaselle }
    if (!this.acceso) { this.acceso = true; this.g.visible = true; this.v.colpoAltro = (r) => this.colpo(r); this.v.conGriglia = false }
    for (const m of this.v.maglie) m.me.visible = false
    for (const p of this.pezzi.values()) {
      const s = accesi.has(p.id) ? null : this.caselle.get(this.unitaDi.get(p.id)!)
      p.meta.set(...(s ?? [0, 0, 0]))
      this.colora(p)
    }
    this.anima()
  }

  /** Il riquadro di sagoma e caselle, per inquadrare tutto. */
  riquadro (): THREE.Box3 {
    const b = this.v.box.clone()
    for (const p of this.pezzi.values()) { const s = this.caselle.get(this.unitaDi.get(p.id)!) ?? [0, 0, 0]; b.expandByPoint(new THREE.Vector3(p.min[0] + s[0], p.min[1] + s[1], p.min[2] + s[2])); b.expandByPoint(new THREE.Vector3(p.max[0] + s[0], p.max[1] + s[1], p.max[2] + s[2])) }
    return b
  }

  /** L'unità sotto il puntatore (il pezzo staccato, o quello che sta sotto la sagoma in quel punto), o null. */
  sotto (ray: THREE.Raycaster): { pezzo: string; unita: string } | null {
    const h = this.primo(ray); if (!h) return null
    const id = this.ordine[this.diTri[h.tri]]; if (id == null) return null
    return { pezzo: id, unita: this.unitaDi.get(id) ?? id }
  }

  /** L'altezza della cima di un pezzo (per ordinare l'elenco dall'alto in basso). */
  cima (id: string): number { return this.pezzi.get(id)?.max[1] ?? 0 }

  /** Un'unità in luce (sotto il puntatore o sopra la sua riga nell'elenco); null = nessuna. */
  evidenzia (unita: string | null) {
    if (unita === this.sopra) return
    this.sopra = unita
    for (const p of this.pezzi.values()) this.colora(p)
    this.v.segnaSporco()
  }

  /** Torna al modello intero (le maglie vere si rivedono). */
  spegni () {
    if (!this.acceso) return
    this.acceso = false; this.g.visible = false; cancelAnimationFrame(this.animazione)
    for (const m of this.v.maglie) m.me.visible = true
    this.v.colpoAltro = null; this.v.conGriglia = true; this.v.segnaSporco()
  }

  /** Un modello nuovo: via tutto. */
  svuota () {
    this.spegni()
    for (const p of this.pezzi.values()) for (const q of p.parti) q.me.geometry.dispose()
    this.g.clear(); this.sagoma.clear(); this.g.add(this.sagoma); this.pezzi.clear(); this.ordine = []; this.firma = ''; this.firmaCaselle = ''; this.caselle.clear(); this.sopra = null
  }

  private ingombri (): Ingombro[] {
    const per = new Map<string, Ingombro>()
    for (const p of this.pezzi.values()) {
      const k = this.unitaDi.get(p.id)!, u = per.get(k)
      if (!u) per.set(k, { chiave: k, min: [...p.min], max: [...p.max] })
      else for (let i = 0; i < 3; i++) { u.min[i] = Math.min(u.min[i], p.min[i]); u.max[i] = Math.max(u.max[i], p.max[i]) }
    }
    return [...per.values()]
  }

  /** Il materiale del modo di vista della maglia; in luce = un velo dorato, per vedere che cosa indichi. */
  private colora (p: Pezzo) {
    const luce = this.sopra != null && (p.id === this.sopra || this.unitaDi.get(p.id) === this.sopra)
    for (const q of p.parti) {
      const m = (Array.isArray(q.da.material) ? q.da.material[0] : q.da.material) as THREE.MeshStandardMaterial
      if (!luce) { q.me.material = m; continue }
      let e = this.evidenza.get(m)
      if (!e) { const c = m.clone(); if ('emissive' in c) { c.emissive = new THREE.Color(0x8a6420); c.emissiveIntensity = 0.8 } else (c as unknown as THREE.MeshBasicMaterial).color = new THREE.Color(0xf0c060); this.evidenza.set(m, e = c) }
      q.me.material = e
    }
  }

  private costruisci (lista: PezzoEsploso[]) {
    for (const p of this.pezzi.values()) for (const q of p.parti) q.me.geometry.dispose()
    this.g.clear(); this.sagoma.clear(); this.g.add(this.sagoma); this.pezzi.clear(); this.sopra = null
    const t = this.v.triangoli, nt = t.length / 9
    this.ordine = lista.map((p) => p.id); this.diTri = new Int32Array(nt).fill(-1)
    lista.forEach((p, i) => { for (let x = 0; x < nt; x++) if (p.f[x]) this.diTri[x] = i })
    const ingombro = lista.map(() => ({ min: [Infinity, Infinity, Infinity] as Xyz, max: [-Infinity, -Infinity, -Infinity] as Xyz }))
    for (let x = 0; x < nt; x++) {
      const i = this.diTri[x]; if (i < 0) continue
      const b = ingombro[i]
      for (let k = 0; k < 9; k++) { const c = k % 3, w = t[x * 9 + k]; if (w < b.min[c]) b.min[c] = w; if (w > b.max[c]) b.max[c] = w }
    }
    lista.forEach((p, i) => this.pezzi.set(p.id, { id: p.id, parti: [], ora: new THREE.Vector3(), meta: new THREE.Vector3(), ...ingombro[i] }))
    for (const m of this.v.maglie) {
      m.me.updateWorldMatrix(true, false)
      // la sagoma: tutto il modello, prima la profondità (così si vede solo la pelle davanti) poi il velo grigio;
      // spinta un filo indietro, così i pezzi accesi al loro posto restano puliti
      for (const [mat, ordine] of [[this.matProfondita, 1], [this.matSagoma, 0]] as const) {
        const s = new THREE.Mesh(m.me.geometry, mat); s.matrixAutoUpdate = false; s.matrix.copy(m.me.matrixWorld); s.renderOrder = ordine; s.userData.da = m.da
        this.sagoma.add(s)
      }
      // una maglia per (pezzo, maglia vera): attributi condivisi, indice coi soli suoi triangoli
      const ix = m.me.geometry.index!, n = ix.count / 3, liste = new Map<number, number[]>()
      for (let f = 0; f < n; f++) { const i = this.diTri[m.da + f]; if (i < 0) continue; let l = liste.get(i); if (!l) liste.set(i, l = []); l.push(f) }
      for (const [i, facce] of liste) {
        const g = new THREE.BufferGeometry()
        for (const [nome, a] of Object.entries(m.me.geometry.attributes)) g.setAttribute(nome, a)
        const sub = ix.count > 65535 ? new Uint32Array(facce.length * 3) : new Uint16Array(facce.length * 3)
        facce.forEach((f, j) => { sub[j * 3] = ix.getX(f * 3); sub[j * 3 + 1] = ix.getX(f * 3 + 1); sub[j * 3 + 2] = ix.getX(f * 3 + 2) })
        g.setIndex(new THREE.BufferAttribute(sub, 1)); g.computeBoundsTree({ indirect: true })
        const me = new THREE.Mesh(g, m.me.material); me.matrixAutoUpdate = false; me.matrix.copy(m.me.matrixWorld)
        this.g.add(me)
        this.pezzi.get(this.ordine[i])!.parti.push({ me, tri: Uint32Array.from(facce, (f) => m.da + f), base: m.me.matrixWorld.clone(), da: m.me })
      }
    }
  }

  /** Gli spostamenti scorrono verso la meta in un quinto di secondo. */
  private anima () {
    cancelAnimationFrame(this.animazione)
    const passo = () => {
      let ancora = false
      for (const p of this.pezzi.values()) {
        p.ora.lerp(p.meta, 0.35); if (p.ora.distanceToSquared(p.meta) < 1e-8) p.ora.copy(p.meta); else ancora = true
        for (const q of p.parti) { q.me.matrix.copy(q.base).premultiply(new THREE.Matrix4().makeTranslation(p.ora.x, p.ora.y, p.ora.z)); q.me.matrixWorldNeedsUpdate = true }
      }
      this.v.segnaSporco()
      if (ancora) this.animazione = requestAnimationFrame(passo)
    }
    passo()
  }

  /** Il primo colpo fra i pezzi (dove stanno ora) e la sagoma: il triangolo vero e il punto al posto vero. */
  private primo (ray: THREE.Raycaster): (Colpo & { distanza: number }) | null {
    ;(ray as THREE.Raycaster & { firstHitOnly?: boolean }).firstHitOnly = true
    const parti: Parte[] = [], ora = new Map<THREE.Object3D, THREE.Vector3>()
    for (const p of this.pezzi.values()) for (const q of p.parti) { parti.push(q); ora.set(q.me, p.ora) }
    const sagome = this.sagoma.children.filter((s) => (s as THREE.Mesh).material === this.matSagoma)
    let migliore: (Colpo & { distanza: number }) | null = null
    for (const h of [ray.intersectObjects(parti.map((q) => q.me), false)[0], ray.intersectObjects(sagome, false)[0]]) {
      if (!h || h.faceIndex == null || !h.face || (migliore && migliore.distanza <= h.distance)) continue
      const q = parti.find((x) => x.me === h.object), s = q ? ora.get(h.object)! : new THREE.Vector3()
      const n = h.face.normal.clone().transformDirection(h.object.matrixWorld)
      migliore = { punto: h.point.clone().sub(s).toArray() as Xyz, normale: n.toArray() as Xyz, tri: q ? q.tri[h.faceIndex] : (h.object.userData.da as number) + h.faceIndex, distanza: h.distance }
    }
    return migliore
  }

  private colpo (ray: THREE.Raycaster): Colpo | null {
    const h = this.primo(ray); if (!h) return null
    return { punto: h.punto, normale: h.normale, tri: h.tri }
  }
}
