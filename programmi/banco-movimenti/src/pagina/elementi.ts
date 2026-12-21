// GLI ELEMENTI DEL TAVOLO nella vista: modelli (con animazioni ed espressioni) ed effetti, in fila da sinistra a
// destra. Un unico orologio per tutto il tavolo: le animazioni e gli effetti partono insieme e la barra del tempo li
// sposta tutti (così due archetipi con la stessa clip si confrontano passo per passo).
import * as THREE from 'three'
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'
import * as EF from './effetti.ts'
import type { Effetto, Elemento } from './forme.ts'
import { cam, scatola, tavolo } from './vista.ts'

export interface Vivo {
  e: Elemento
  gruppo: THREE.Group
  mixer?: THREE.AnimationMixer
  clip: THREE.AnimationClip[]
  azione?: THREE.AnimationAction
  morph: { mesh: THREE.Mesh; indice: number }[][]   // per nome di espressione: dove sta in ogni maglia
  nomiMorph: string[]
  pesoFisso: number                                  // il peso dell'espressione scelta quando non «respira»
  respira: boolean                                   // l'espressione sale e scende col tempo del tavolo
  effetto?: EF.Disegnato
  info: string
  errore?: string
}

export const CORRETTIVA = /^corr[ _]/i
export const vivi = new Map<string, Vivo>()
export const orologio = { tempo: 0, pausa: false, velocita: 1 }

/** Un glb senza materiale (metallo pieno di riserva) esce nero: si fa opaco (lezione del banco di scultura). */
function sistemaMateriali (g: THREE.Object3D) {
  g.traverse((o) => {
    const m = (o as THREE.Mesh).material as THREE.MeshStandardMaterial | undefined
    if (!m || !(o as THREE.Mesh).isMesh) return
    for (const x of Array.isArray(m) ? m : [m]) if (x.isMeshStandardMaterial && x.metalness > 0.9 && !x.metalnessMap && !x.map) { x.metalness = 0; x.roughness = 0.8 }
  })
}

export async function caricaModello (e: Elemento, byte: Uint8Array): Promise<Vivo> {
  const buf = byte.buffer.slice(byte.byteOffset, byte.byteOffset + byte.byteLength) as ArrayBuffer
  const gltf = await new GLTFLoader().parseAsync(e.file.toLowerCase().endsWith('.gltf') ? new TextDecoder().decode(buf) : buf, '')
  const g = new THREE.Group(); g.add(gltf.scene); sistemaMateriali(gltf.scene)
  const v: Vivo = { e, gruppo: g, clip: gltf.animations, morph: [], nomiMorph: [], pesoFisso: 1, respira: true, info: '' }
  if (v.clip.length) v.mixer = new THREE.AnimationMixer(gltf.scene)
  const nomi = new Map<string, { mesh: THREE.Mesh; indice: number }[]>()
  let ossa = 0, maglie = 0
  gltf.scene.traverse((o) => {
    if ((o as THREE.Bone).isBone) ossa++
    const m = o as THREE.Mesh
    if (!m.isMesh) return
    maglie++
    for (const [n, i] of Object.entries(m.morphTargetDictionary ?? {})) { if (!nomi.has(n)) nomi.set(n, []); nomi.get(n)!.push({ mesh: m, indice: i }) }
  })
  // le forme correttive (corr …, cotte nelle animazioni dagli archetipi animabili) non sono espressioni da scegliere
  const tutte = [...nomi.keys()], correttive = tutte.filter((n) => CORRETTIVA.test(n)).length
  v.nomiMorph = tutte.filter((n) => !CORRETTIVA.test(n)); v.morph = v.nomiMorph.map((n) => nomi.get(n)!)
  v.info = `${maglie} maglie · ${ossa} ossa · ${v.clip.length} animazioni · ${v.nomiMorph.length} espressioni${correttive ? ` · ${correttive} forme correttive` : ''}`
  if (e.clip) suona(v, e.clip)
  return v
}

export function caricaEffetto (e: Elemento, x: Effetto): Vivo {
  const d = EF.disegna(x)
  return { e, gruppo: d.gruppo, clip: [], morph: [], nomiMorph: [], pesoFisso: 1, respira: true, effetto: d, info: `${x.forma === 'terra' ? 'a terra' : 'in piedi'} · ${x.misura[0]}×${x.misura[1]} m · ciclo ${x.ciclo} s${x.credito ? ' · ' + x.credito : ''}` }
}

/** Fa partire una clip del modello (vuoto = riposo), legata all'orologio del tavolo. */
export function suona (v: Vivo, nome: string) {
  v.azione?.stop(); v.azione = undefined
  const c = v.clip.find((x) => x.name === nome)
  if (!c || !v.mixer) { v.gruppo.children[0]?.traverse((o) => { if ((o as THREE.SkinnedMesh).isSkinnedMesh) (o as THREE.SkinnedMesh).skeleton.pose() }); return }
  v.azione = v.mixer.clipAction(c); v.azione.play()
  v.mixer.setTime(orologio.tempo)
}

/** Peso di un'espressione su tutte le maglie del modello (le altre tornano a zero). */
export function esprimi (v: Vivo, nome: string | undefined, peso: number) {
  v.morph.forEach((dove, i) => { const p = v.nomiMorph[i] === nome ? peso : 0; for (const { mesh, indice } of dove) if (mesh.morphTargetInfluences) mesh.morphTargetInfluences[indice] = p })
}

/** Quanto dura il giro del tavolo: la clip più lunga in uso, o il ciclo più lungo degli effetti (minimo 2 s). */
export function durata () {
  let d = 0
  for (const v of vivi.values()) {
    if (!v.e.visibile) continue
    if (v.azione) d = Math.max(d, v.azione.getClip().duration)
    if (v.effetto) d = Math.max(d, v.effetto.effetto.ciclo)
  }
  return d || 2
}

/** In fila nell'ordine del tavolo, con un po' d'aria fra uno e l'altro, centrati sullo zero. La fila va da sinistra a
 *  destra; nelle viste di lato va in profondità, così di lato si vedono uno accanto all'altro (pc2 21/12: nella vista
 *  Lato i quattro archetipi si coprivano). */
export const fila = { asse: 'x' as 'x' | 'z', codici: [] as string[] }
export function disponi (codici = fila.codici) {
  fila.codici = codici
  const a = fila.asse
  const ordine = codici.map((c) => vivi.get(c)).filter((v): v is Vivo => !!v && v.e.visibile)
  const larghi = ordine.map((v) => {
    v.gruppo.position.set(0, 0, 0)
    const b = scatola(v.gruppo)
    if (b.isEmpty()) return { v, l: 1, c: 0 }
    return { v, l: Math.max(0.3, b.max[a] - b.min[a]), c: (b.max[a] + b.min[a]) / 2 }
  })
  const aria = 0.35, tot = larghi.reduce((s, x) => s + x.l, 0) + aria * Math.max(0, larghi.length - 1)
  let x = -tot / 2
  for (const { v, l, c } of larghi) { v.gruppo.position[a] = (a === 'z' ? -1 : 1) * (x + l / 2) - c; x += l + aria }
  for (const v of vivi.values()) v.gruppo.visible = v.e.visibile
}

export function metti (v: Vivo) { vivi.get(v.e.codice)?.gruppo.removeFromParent(); vivi.set(v.e.codice, v); tavolo.add(v.gruppo) }
export function togli (codice: string) { const v = vivi.get(codice); if (!v) return; v.mixer?.stopAllAction(); v.gruppo.removeFromParent(); vivi.delete(codice) }

/** Un passo dell'orologio: le animazioni seguono il tempo del tavolo, gli effetti pure. */
export function passo (dt: number) {
  if (!orologio.pausa) orologio.tempo += dt * orologio.velocita
  for (const v of vivi.values()) {
    if (v.mixer) v.mixer.setTime(orologio.tempo)
    if (v.effetto) EF.aggiorna(v.effetto, orologio.tempo, cam)
    if (v.e.espressione) esprimi(v, v.e.espressione, v.respira ? 0.5 - 0.5 * Math.cos(orologio.tempo * Math.PI) : v.pesoFisso)   // sale in 1 s, scende in 1 s
  }
}
