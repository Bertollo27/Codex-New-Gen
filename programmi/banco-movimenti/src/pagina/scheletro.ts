// I PUNTI PRINCIPALI DELLO SCHELETRO (Nico 21/12: «poter accendere e spegnere la visualizzazione dei punti principali
// dello scheletro dei movimenti»): testa, collo, petto, bacino, spalle, gomiti, polsi, anche, ginocchia, caviglie,
// riconosciuti dal nome dell'osso nelle convenzioni più comuni (MakeHuman, Mixamo, VRM, Blender .L/.R). Pallini sopra
// il modello (sinistra azzurro, destra rosso, centro oro) e segmenti fra un punto e il suo punto padre.
import * as THREE from 'three'

export type Parte = 'testa' | 'collo' | 'petto' | 'bacino' | 'spalla' | 'gomito' | 'polso' | 'anca' | 'ginocchio' | 'caviglia'
export type Lato = 'sx' | 'dx' | 'centro'
export interface Punto { osso: THREE.Bone; parte: Parte; lato: Lato }

// l'ordine conta: il primo che combacia vince (es. «upperleg» prima di «leg»)
const PARTI: [Parte, RegExp][] = [
  ['testa', /^(head|j_bip_c_head)$|(^|[:_])head$/i],
  ['collo', /^neck0?1$|^neck$|(^|[:_])neck$/i],
  ['petto', /^spine0?3$|chest$|^spine2$|(^|[:_])spine2$/i],
  ['bacino', /^(root|hips?|pelvis)$|(^|[:_])hips$/i],
  ['spalla', /upper_?arm0?1|upperarm$|(left|right)arm$|^arm[._]?[lr]$/i],
  ['gomito', /lower_?arm0?1|lowerarm$|forearm/i],
  ['polso', /wrist|(left|right)hand$|^hand[._]?[lr]$|hand$/i],
  ['anca', /upper_?leg0?1|upperleg$|upleg|thigh/i],
  ['ginocchio', /lower_?leg0?1|lowerleg$|(left|right)leg$|^leg[._]?[lr]$|shin|calf/i],
  ['caviglia', /^foot|foot$|ankle/i],
]
// three toglie i punti dai nomi delle ossa (upperarm01.L → upperarm01L): il lato si legge anche dalla L o R maiuscola
// in fondo dopo una minuscola o una cifra
const latoDi = (n: string): Lato => /left|[._ -]l$|^l[._]/i.test(n) || /[a-z0-9]L$/.test(n) ? 'sx' : /right|[._ -]r$|^r[._]/i.test(n) || /[a-z0-9]R$/.test(n) ? 'dx' : 'centro'
const COLORI: Record<Lato, string> = { sx: '#4aa3ff', dx: '#ff5a5a', centro: '#e0b04f' }

/** I punti principali di un modello (uno per parte e lato: il primo osso nell'ordine dell'albero). */
export function punti (radice: THREE.Object3D): Punto[] {
  const out: Punto[] = [], visti = new Set<string>()
  radice.traverse((o) => {
    const b = o as THREE.Bone; if (!b.isBone) return
    const nome = b.name.replace(/^mixamorig\d*:?/i, '')
    const p = PARTI.find(([, re]) => re.test(nome))?.[0]; if (!p) return
    if (/finger|thumb|index|middle|ring|pinky|toe|eye|oculi|breast|twist|02|end$/i.test(nome) && !(p === 'petto' && /spine02/i.test(nome))) return
    const lato = p === 'testa' || p === 'collo' || p === 'petto' || p === 'bacino' ? 'centro' : latoDi(nome)
    const k = `${p}:${lato}`; if (visti.has(k)) return
    visti.add(k); out.push({ osso: b, parte: p, lato })
  })
  return out
}

export interface Disegno { gruppo: THREE.Group; aggiorna (): void; punti: Punto[] }

/** Pallini e segmenti sopra il modello, sempre visibili (niente profondità), da aggiornare a ogni fotogramma. */
export function disegna (radice: THREE.Object3D, altezza: number): Disegno {
  const pp = punti(radice), g = new THREE.Group(); g.renderOrder = 10
  const r = Math.max(0.008, altezza * 0.011)
  const sfera = new THREE.SphereGeometry(r, 12, 8)
  const pallini = pp.map((p) => { const m = new THREE.Mesh(sfera, new THREE.MeshBasicMaterial({ color: COLORI[p.lato], depthTest: false, transparent: true, opacity: 0.95 })); m.renderOrder = 11; g.add(m); return m })
  // il padre di un punto: il primo antenato che è anch'esso un punto
  const indice = new Map(pp.map((p, i) => [p.osso, i]))
  const coppie: [number, number][] = []
  pp.forEach((p, i) => { for (let o = p.osso.parent; o; o = o.parent) { const j = indice.get(o as THREE.Bone); if (j !== undefined) { coppie.push([j, i]); break } } })
  const pos = new Float32Array(coppie.length * 6)
  const linee = new THREE.LineSegments(new THREE.BufferGeometry().setAttribute('position', new THREE.BufferAttribute(pos, 3)), new THREE.LineBasicMaterial({ color: '#f2efe6', depthTest: false, transparent: true, opacity: 0.8 }))
  linee.renderOrder = 10; linee.frustumCulled = false; g.add(linee)
  const v = new THREE.Vector3()
  return {
    gruppo: g, punti: pp,
    aggiorna () {
      g.parent?.updateMatrixWorld()
      const inv = new THREE.Matrix4().copy(g.parent?.matrixWorld ?? new THREE.Matrix4()).invert()
      pp.forEach((p, i) => { p.osso.getWorldPosition(v).applyMatrix4(inv); pallini[i].position.copy(v) })
      coppie.forEach(([a, b], k) => { pos.set(pallini[a].position.toArray(), k * 6); pos.set(pallini[b].position.toArray(), k * 6 + 3) })
      linee.geometry.attributes.position.needsUpdate = true
    },
  }
}
