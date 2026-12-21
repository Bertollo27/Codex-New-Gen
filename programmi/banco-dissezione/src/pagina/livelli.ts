// IL MODELLO A LIVELLI (Nico 21/12: «in libreria quando un pezzo viene diviso dal dissettore il modello viene sempre
// caricato nella versione a livelli»). Dai pezzi confermati si costruisce un .glb: un nodo per gruppo (Corpo, Vestito,
// Armatura, Accessorio, Da classificare), una maglia per pezzo col suo nome e negli extras zona, materiale e tag; il
// codice del fascicolo negli extras della scena. Triangoli, UV e materiali sono quelli originali del modello.
// Formato concordato col banco dello scultore (21/12). Solo disegno e conti di geometria: il file lo scrive il programma.
import * as THREE from 'three'
import { GLTFExporter } from 'three/examples/jsm/exporters/GLTFExporter.js'
import type { Vista3d } from './vista3d.ts'

export const FORMATO_LIVELLI = 'banco-livelli/1'

/** Un pezzo come lo dà la pagina delle zone: i suoi triangoli (uno per triangolo comune) e la classificazione. */
export interface PezzoLivelli { nome: string; f: Uint8Array; gruppo?: string; corpo?: string; materiale: string; tag?: string[]; insieme?: string }

/** Copia nella geometria nuova i triangoli scelti di una maglia, coi vertici rinumerati e i gruppi di materiale. */
function ritaglia (g: THREE.BufferGeometry, scelti: number[]): THREE.BufferGeometry {
  const ix = g.index!, mappa = new Map<number, number>(), vecchi: number[] = []
  const mat = new Int32Array(ix.count / 3).fill(-1)
  g.groups.forEach((gr, i) => { for (let t = gr.start / 3; t < (gr.start + gr.count) / 3 && t < mat.length; t++) mat[t] = gr.materialIndex ?? i })
  // i triangoli in ordine di materiale, così ogni materiale è un tratto solo
  const ordinati = g.groups.length ? [...scelti].sort((a, b) => mat[a] - mat[b]) : scelti
  const nuovo: number[] = []
  for (const t of ordinati) for (let k = 0; k < 3; k++) {
    const v = ix.getX(t * 3 + k); let n = mappa.get(v)
    if (n === undefined) { n = vecchi.length; mappa.set(v, n); vecchi.push(v) }
    nuovo.push(n)
  }
  const r = new THREE.BufferGeometry()
  for (const [nome, a] of Object.entries(g.attributes)) {
    const at = a as THREE.BufferAttribute, k = at.itemSize, Tipo = (at.array.constructor as Float32ArrayConstructor)
    const arr = new Tipo(vecchi.length * k)
    for (let i = 0; i < vecchi.length; i++) for (let j = 0; j < k; j++) arr[i * k + j] = at.getComponent(vecchi[i], j)
    r.setAttribute(nome, new THREE.BufferAttribute(arr, k, at.normalized))
  }
  r.setIndex(vecchi.length > 65535 ? new THREE.BufferAttribute(new Uint32Array(nuovo), 1) : new THREE.BufferAttribute(new Uint16Array(nuovo), 1))
  if (g.groups.length) {
    let inizio = 0
    for (let i = 0; i <= ordinati.length; i++) {
      if (i === ordinati.length || (i > inizio && mat[ordinati[i]] !== mat[ordinati[inizio]])) { r.addGroup(inizio * 3, (i - inizio) * 3, Math.max(0, mat[ordinati[inizio]])); inizio = i }
    }
  }
  return r
}

/** Costruisce la scena a livelli e la dà come .glb. `pezzi` = i pezzi della divisione; ciò che resta fuori va in «Da classificare». */
export async function costruisciLivelli (vista: Vista3d, pezzi: PezzoLivelli[], codice: string): Promise<{ byte: Uint8Array; pezzi: number }> {
  const nt = vista.triangoli.length / 9, preso = new Uint8Array(nt)
  for (const p of pezzi) for (let t = 0; t < nt; t++) if (p.f[t]) preso[t] = 1
  const resto = new Uint8Array(nt); let nResto = 0
  for (let t = 0; t < nt; t++) if (!preso[t]) { resto[t] = 1; nResto++ }
  const tutti: PezzoLivelli[] = [...pezzi, ...(nResto ? [{ nome: 'Resto', f: resto, gruppo: 'Da classificare', materiale: 'da decidere' }] : [])]
  const scena = new THREE.Scene(); scena.name = 'Modello a livelli'
  scena.userData = { formato: FORMATO_LIVELLI, banco: codice }
  const gruppi = new Map<string, THREE.Group>(), insiemi = new Map<string, THREE.Group>()
  for (const m of vista.maglie) m.me.updateWorldMatrix(true, false)
  let fatti = 0
  for (const p of tutti) {
    const nomeGruppo = p.gruppo || 'Da classificare'
    let gr = gruppi.get(nomeGruppo)
    if (!gr) { gr = new THREE.Group(); gr.name = nomeGruppo; gruppi.set(nomeGruppo, gr); scena.add(gr) }
    // una maglia per pezzo: se il pezzo prende triangoli da più maglie del modello, ogni parte è un figlio del pezzo
    const nodo = new THREE.Group(); nodo.name = p.nome
    nodo.userData = { zona: p.corpo ?? null, materiale: p.materiale, tag: p.tag ?? [] }
    for (const m of vista.maglie) {
      const n = m.me.geometry.index!.count / 3, scelti: number[] = []
      for (let t = 0; t < n; t++) if (p.f[m.da + t]) scelti.push(t)
      if (!scelti.length) continue
      const me = new THREE.Mesh(ritaglia(m.me.geometry, scelti), m.orig)
      me.name = p.nome; me.userData = { ...nodo.userData }
      m.me.matrixWorld.decompose(me.position, me.quaternion, me.scale)
      nodo.add(me)
    }
    if (!nodo.children.length) continue
    // i pezzi di un gruppo composto (Componi) stanno sotto un nodo col nome del gruppo
    let dove: THREE.Object3D = gr
    if (p.insieme) { const k = nomeGruppo + '/' + p.insieme; let ins = insiemi.get(k); if (!ins) { ins = new THREE.Group(); ins.name = p.insieme; ins.userData = { insieme: true }; insiemi.set(k, ins); gr.add(ins) } dove = ins }
    // con una parte sola il pezzo È la maglia (niente nodo vuoto in mezzo)
    if (nodo.children.length === 1) dove.add(nodo.children[0]); else dove.add(nodo)
    if (p !== tutti[pezzi.length]) fatti++
  }
  const buf = await new GLTFExporter().parseAsync(scena, { binary: true, onlyVisible: false }) as ArrayBuffer
  for (const gr of gruppi.values()) gr.traverse((x) => { const me = x as THREE.Mesh; if (me.isMesh) me.geometry.dispose() })
  return { byte: new Uint8Array(buf), pezzi: fatti }
}
