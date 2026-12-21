// I MOMENTI CHIAVE di un'animazione (Nico 21/12: «la separazione del tempo che evidenzia i momenti clou»): si
// campiona la clip (30 al secondo) e si cercano
//   · appoggio / stacco di ogni piede: il piede scende vicino al suo punto più basso e quasi si ferma, poi riparte;
//   · pose estreme: i momenti in cui tutto il corpo rallenta (minimi della velocità dei punti principali), cioè dove
//     un movimento finisce e ne comincia un altro (il colpo arriva, il braccio è tutto indietro…).
// Solo lettura della clip: alla fine il modello torna al tempo del tavolo.
import * as THREE from 'three'
import type { Punto } from './scheletro.ts'

export type Genere = 'appoggio' | 'stacco' | 'estremo'
export interface Momento { t: number; genere: Genere; nome: string }

const PASSO = 1 / 30

export function calcola (mixer: THREE.AnimationMixer, durata: number, punti: Punto[], radice: THREE.Object3D, tornaA: number): Momento[] {
  if (!punti.length || durata <= 0) return []
  const n = Math.max(2, Math.round(durata / PASSO)), dt = durata / n
  const pos: THREE.Vector3[][] = []
  const inv = new THREE.Matrix4()
  for (let k = 0; k <= n; k++) {
    mixer.setTime(Math.min(k * dt, durata - 1e-4)); radice.updateMatrixWorld(true)
    inv.copy(radice.matrixWorld).invert()
    pos.push(punti.map((p) => p.osso.getWorldPosition(new THREE.Vector3()).applyMatrix4(inv)))
  }
  mixer.setTime(tornaA)
  const out: Momento[] = []
  const altezza = Math.max(0.1, ...pos.flat().map((v) => v.y)) - Math.min(...pos.flat().map((v) => v.y))
  // piedi: vicino al punto più basso (entro il 2,5% dell'altezza) e lenti (meno del 25% dell'altezza al secondo)
  for (const lato of ['sx', 'dx'] as const) {
    const i = punti.findIndex((p) => p.parte === 'caviglia' && p.lato === lato); if (i < 0) continue
    const yy = pos.map((f) => f[i].y), basso = Math.min(...yy)
    const giu = pos.map((f, k) => {
      const prima = pos[Math.max(0, k - 1)][i], dopo = pos[Math.min(n, k + 1)][i]
      const v = Math.hypot(dopo.x - prima.x, dopo.z - prima.z) / (2 * dt)
      return f[i].y - basso < altezza * 0.025 && v < altezza * 0.25
    })
    if (giu.every(Boolean) || !giu.some(Boolean)) continue   // sempre a terra o mai: nessun appoggio da segnare
    const piede = lato === 'sx' ? 'sinistro' : 'destro'
    for (let k = 1; k <= n; k++) {
      if (giu[k] && !giu[k - 1]) out.push({ t: k * dt, genere: 'appoggio', nome: `appoggio del piede ${piede}` })
      if (!giu[k] && giu[k - 1]) out.push({ t: k * dt, genere: 'stacco', nome: `stacco del piede ${piede}` })
    }
  }
  // pose estreme: minimi locali della velocità totale, sotto il 45% della media, almeno 0,2 s l'uno dall'altro
  const vel = pos.map((f, k) => { const a = pos[Math.max(0, k - 1)], b = pos[Math.min(n, k + 1)]; return f.reduce((s, _, j) => s + b[j].distanceTo(a[j]), 0) / (2 * dt) })
  const media = vel.reduce((s, x) => s + x, 0) / vel.length
  let ultimo = -1
  for (let k = 1; k < n; k++) {
    if (vel[k] <= vel[k - 1] && vel[k] < vel[k + 1] && vel[k] < media * 0.45 && (ultimo < 0 || (k - ultimo) * dt >= 0.2)) {
      out.push({ t: k * dt, genere: 'estremo', nome: 'posa estrema (il corpo quasi si ferma)' }); ultimo = k
    }
  }
  return out.sort((a, b) => a.t - b.t)
}
