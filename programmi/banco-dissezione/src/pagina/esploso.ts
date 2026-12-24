// L'ESPLOSO DEI PEZZI (Nico 24/12: «toglierei la divisione per zone, i gruppi sconfinano da una zona all'altra; farei
// un esploso dei pezzi che quando selezionati si mettono al posto originale»). Ogni pezzo si allontana dal centro del
// modello lungo la direzione del suo baricentro; quelli accesi (e il resto non diviso) stanno al loro posto, così il
// gruppo si ricompone mentre lo fai. Un gruppo già fatto si sposta tutto insieme. Solo disegno e puntamento: il modello
// vero non si muove, le maglie dell'esploso condividono i suoi attributi (texture comprese) con un indice per pezzo.
import * as THREE from 'three'
import type { Colpo, Vista3d } from './vista3d.ts'

type Xyz = [number, number, number]
export interface PezzoEsploso { id: string; f: Uint8Array; n?: number }
interface Parte { me: THREE.Mesh; tri: Uint32Array; base: THREE.Matrix4; da: THREE.Mesh }
interface Unita { pezzi: string[]; spinta: THREE.Vector3; ora: THREE.Vector3; meta: THREE.Vector3; parti: Parte[] }

/** Lo spostamento di un'unità: dal centro del modello verso il suo baricentro, quanto × la distanza (0 = al posto). */
export function spinta (centro: Xyz, baricentro: Xyz, quanto: number, minimo: number): Xyz {
  const d = [baricentro[0] - centro[0], baricentro[1] - centro[1], baricentro[2] - centro[2]], l = Math.hypot(d[0], d[1], d[2])
  if (l < 1e-9) return [0, 0, quanto * minimo]   // al centro esatto: un passo in avanti, per staccarlo dagli altri
  const k = quanto * Math.max(l, minimo) / l
  return [d[0] * k, d[1] * k, d[2] * k]
}

export class Esploso {
  private v: Vista3d
  private g = new THREE.Group()
  private unita = new Map<string, Unita>()
  private diPezzo = new Map<string, string>()
  private firma = ''
  private acceso = false
  private animazione = 0
  private evidenza = new Map<THREE.Material, THREE.Material>()
  quanto = 0.6

  constructor (v: Vista3d) { this.v = v; this.g.visible = false; v.scena.add(this.g) }

  get attivo () { return this.acceso }

  /**
   * I pezzi da mostrare (con la loro unità: il gruppo a cui appartengono, se c'è) e quelli al loro posto. Le maglie si
   * rifanno solo se cambiano i pezzi; altrimenti si spostano soltanto.
   */
  mostra (pezzi: PezzoEsploso[], gruppoDi: Map<string, string>, alPosto: Set<string>) {
    const firma = pezzi.map((p) => `${p.id}:${p.n ?? ''}:${gruppoDi.get(p.id) ?? ''}`).join('|') + `#${this.v.maglie.length}`
    if (firma !== this.firma) { this.costruisci(pezzi, gruppoDi); this.firma = firma }
    if (!this.acceso) { this.acceso = true; this.g.visible = true; for (const m of this.v.maglie) m.me.visible = false; this.v.colpoAltro = (r) => this.colpo(r) }
    for (const [k, u] of this.unita) {
      const fermo = k === '' || u.pezzi.some((p) => alPosto.has(p))
      u.meta.copy(fermo ? new THREE.Vector3() : u.spinta.clone().multiplyScalar(this.quanto / 0.6))
      for (const p of u.parti) p.me.material = this.materiale(p.da, u.pezzi.some((x) => alPosto.has(x)) && k !== '')
    }
    this.anima()
  }

  /** Torna al modello intero (le maglie vere si rivedono). */
  spegni () {
    if (!this.acceso) return
    this.acceso = false; this.g.visible = false; cancelAnimationFrame(this.animazione)
    for (const m of this.v.maglie) m.me.visible = true
    this.v.colpoAltro = null; this.v.segnaSporco()
  }

  /** Un modello nuovo: via tutto. */
  svuota () {
    this.spegni()
    for (const c of this.g.children) (c as THREE.Mesh).geometry?.dispose()
    this.g.clear(); this.unita.clear(); this.diPezzo.clear(); this.firma = ''
  }

  /** Il materiale del modo di vista della maglia; acceso = un velo di luce sopra, per vedere cosa stai prendendo. */
  private materiale (da: THREE.Mesh, evidenza: boolean): THREE.Material {
    const m = (Array.isArray(da.material) ? da.material[0] : da.material) as THREE.MeshStandardMaterial
    if (!evidenza) return m
    let e = this.evidenza.get(m)
    if (!e) { const c = m.clone(); c.emissive = new THREE.Color(0x2a6f8f); c.emissiveIntensity = 0.9; this.evidenza.set(m, e = c) }
    return e
  }

  private costruisci (pezzi: PezzoEsploso[], gruppoDi: Map<string, string>) {
    for (const c of this.g.children) (c as THREE.Mesh).geometry?.dispose()
    this.g.clear(); this.unita.clear(); this.diPezzo.clear()
    const t = this.v.triangoli, nt = t.length / 9
    // a chi va ogni triangolo: l'unità del suo pezzo; '' = il resto, che sta fermo
    const unitaDi = new Int32Array(nt).fill(-1), chiavi: string[] = []
    const indice = new Map<string, number>()
    for (const p of pezzi) {
      const k = gruppoDi.get(p.id) ?? p.id; this.diPezzo.set(p.id, k)
      let i = indice.get(k); if (i == null) { i = chiavi.push(k) - 1; indice.set(k, i) }
      for (let x = 0; x < nt; x++) if (p.f[x]) unitaDi[x] = i
    }
    const resto = chiavi.push('') - 1
    for (let x = 0; x < nt; x++) if (unitaDi[x] < 0) unitaDi[x] = resto
    // baricentri (media dei centri dei triangoli) e centro del modello
    const somma = new Float64Array(chiavi.length * 4)
    for (let x = 0; x < nt; x++) {
      const o = x * 9, u = unitaDi[x] * 4
      somma[u] += (t[o] + t[o + 3] + t[o + 6]) / 3; somma[u + 1] += (t[o + 1] + t[o + 4] + t[o + 7]) / 3; somma[u + 2] += (t[o + 2] + t[o + 5] + t[o + 8]) / 3; somma[u + 3]++
    }
    const c = this.v.box.getCenter(new THREE.Vector3()), alto = this.v.box.max.y - this.v.box.min.y
    chiavi.forEach((k, i) => {
      const n = somma[i * 4 + 3] || 1, b: Xyz = [somma[i * 4] / n, somma[i * 4 + 1] / n, somma[i * 4 + 2] / n]
      const s = k === '' ? [0, 0, 0] : spinta([c.x, c.y, c.z], b, 0.6, alto * 0.08)
      this.unita.set(k, { pezzi: pezzi.filter((p) => (gruppoDi.get(p.id) ?? p.id) === k).map((p) => p.id), spinta: new THREE.Vector3(...s), ora: new THREE.Vector3(), meta: new THREE.Vector3(), parti: [] })
    })
    // una maglia per (unità, maglia vera): attributi condivisi, indice coi soli suoi triangoli
    for (const m of this.v.maglie) {
      const ix = m.me.geometry.index!, n = ix.count / 3, liste = new Map<number, number[]>()
      for (let f = 0; f < n; f++) { const u = unitaDi[m.da + f]; let l = liste.get(u); if (!l) liste.set(u, l = []); l.push(f) }
      m.me.updateWorldMatrix(true, false)
      for (const [u, facce] of liste) {
        const g = new THREE.BufferGeometry()
        for (const [nome, a] of Object.entries(m.me.geometry.attributes)) g.setAttribute(nome, a)
        const sub = ix.count > 65535 ? new Uint32Array(facce.length * 3) : new Uint16Array(facce.length * 3)
        facce.forEach((f, j) => { sub[j * 3] = ix.getX(f * 3); sub[j * 3 + 1] = ix.getX(f * 3 + 1); sub[j * 3 + 2] = ix.getX(f * 3 + 2) })
        g.setIndex(new THREE.BufferAttribute(sub, 1)); g.computeBoundsTree({ indirect: true })
        const me = new THREE.Mesh(g, m.me.material); me.matrixAutoUpdate = false; me.matrix.copy(m.me.matrixWorld)
        this.g.add(me)
        this.unita.get(chiavi[u])!.parti.push({ me, tri: Uint32Array.from(facce, (f) => m.da + f), base: m.me.matrixWorld.clone(), da: m.me })
      }
    }
  }

  /** Gli spostamenti scorrono verso la meta in un quinto di secondo. */
  private anima () {
    cancelAnimationFrame(this.animazione)
    const passo = () => {
      let ancora = false
      for (const u of this.unita.values()) {
        u.ora.lerp(u.meta, 0.35); if (u.ora.distanceToSquared(u.meta) < 1e-8) u.ora.copy(u.meta); else ancora = true
        for (const p of u.parti) { p.me.matrix.copy(p.base).premultiply(new THREE.Matrix4().makeTranslation(u.ora.x, u.ora.y, u.ora.z)); p.me.matrixWorldNeedsUpdate = true }
      }
      this.v.segnaSporco()
      if (ancora) this.animazione = requestAnimationFrame(passo)
    }
    passo()
  }

  /** Il pezzo sotto il puntatore, col punto riportato al suo posto vero (così pennello e scelta restano giusti). */
  private colpo (ray: THREE.Raycaster): Colpo | null {
    ;(ray as THREE.Raycaster & { firstHitOnly?: boolean }).firstHitOnly = true
    const parti: Parte[] = [], spinte = new Map<THREE.Object3D, THREE.Vector3>()
    for (const u of this.unita.values()) for (const p of u.parti) { parti.push(p); spinte.set(p.me, u.ora) }
    const h = ray.intersectObjects(parti.map((p) => p.me), false)[0]
    if (!h || h.faceIndex == null || !h.face) return null
    const p = parti.find((q) => q.me === h.object)!, s = spinte.get(h.object)!
    const n = h.face.normal.clone().transformDirection(h.object.matrixWorld)
    return { punto: h.point.clone().sub(s).toArray() as Xyz, normale: n.toArray() as Xyz, tri: p.tri[h.faceIndex] }
  }
}
